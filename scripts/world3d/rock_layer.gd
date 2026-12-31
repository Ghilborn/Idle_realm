class_name RockLayer
extends WorldLayer3D
## The rocky ledges of the hills (RollingHills.Ledge): blocks of stone side by side, moss on their tops, and what has broken off lying
## before them. All are copies of a few stones, made once.

const BLOCKS := 7
const LOOSE := 4
const LIGHT := 2  # up to this quality step

static var _stones: Array[ArrayMesh] = []  # BLOCKS upright blocks, then LOOSE boulders, each about 1 unit wide
static var _pebbles: Array[ArrayMesh] = []
static var _light: Array[ArrayMesh] = []  # the same with a third to half of the triangles, for the quality steps up to LIGHT
static var _stuff: ShaderMaterial

var _nodes := {}  # chunk -> Node3D
var _drawn_light := false


func setup(the_view: World3DView) -> void:
	super(the_view)
	stones()


static func stones() -> Array[ArrayMesh]:
	if _stones.is_empty():
		for i in BLOCKS:
			_stones.append(Rock3D.mesh(Vector3(0.62, 0.62, 0.62), 40 + i, 0.85, 9, true, 40))
			_light.append(Rock3D.mesh(Vector3(0.62, 0.62, 0.62), 40 + i, 0.85, 9, true, 24))
		for i in LOOSE:
			_stones.append(Rock3D.mesh(Vector3(0.55, 0.42, 0.48), 60 + i, 0.4, 13, false, 14))
			_light.append(Rock3D.mesh(Vector3(0.55, 0.42, 0.48), 60 + i, 0.4, 13, false, 10))
	return _stones


## A pebble of a hand to a foot across, in hundreds along a river: few points, no shadow of its own.
static func pebble(i: int) -> ArrayMesh:
	while _pebbles.size() <= i:
		_pebbles.append(Rock3D.mesh(Vector3(0.55, 0.42, 0.48), 60 + _pebbles.size(), 0.4, 13, false, 7))
	return _pebbles[i]


static func _wants_light() -> bool:
	return Quality3D.step >= 0 and Quality3D.step <= LIGHT


static func _mesh_of(i: int, light: bool) -> ArrayMesh:
	return _light[i] if light else _stones[i]


## The quality step may have changed.
func step(_delta: float) -> void:
	if _drawn_light == _wants_light():
		return
	_drawn_light = _wants_light()
	for node: Node3D in _nodes.values():
		for mi: MultiMeshInstance3D in node.get_children():
			mi.multimesh.mesh = _mesh_of(mi.get_meta("stone"), _drawn_light)


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = SetLibrary.outside(SetLibrary.set_material())
		_stuff.set_shader_parameter("stored", false)
		_stuff.set_shader_parameter("rainy", 0.30)
	return _stuff


func load_chunk(chunk: Vector2i) -> bool:
	free_chunk(chunk)
	var gen := world.generator
	if gen.hills == null:
		return true
	var n := world.chunk_size
	var from := Vector2(chunk * n)
	var squares := {}
	for c: Vector2 in [from, from + Vector2(n, 0), from + Vector2(0, n), from + Vector2(n, n)]:
		squares[Vector2i((c / RollingHills.SQUARE).floor())] = true
	var sets := {}
	for sq: Vector2i in squares:
		var l := gen.hills.ledge_of(sq)
		if l != null and Rect2(from, Vector2.ONE * n).has_point(l.at):
			_lay(l, from, sets)
	if sets.is_empty():
		return true
	var node := Node3D.new()
	node.position = Iso3D.place(chunk * n, 0.0)
	for i: int in sets:
		var list: Array = sets[i]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _mesh_of(i, _drawn_light)
		mm.instance_count = list.size()
		for k in list.size():
			mm.set_instance_transform(k, list[k])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.set_meta("stone", i)
		mi.material_override = stuff()
		node.add_child(mi)
	add_child(node)
	_nodes[chunk] = node
	return true


## The stones of a ledge, by number: their places from the middle of the chunk's first cell.
func _lay(l: RollingHills.Ledge, from: Vector2, sets: Dictionary) -> void:
	var gen := world.generator
	var high := Iso3D.up_of_px(Heights.level_px())
	var rng := RandomNumberGenerator.new()
	rng.seed = l.dice
	var along := Vector2(-l.up.y, l.up.x)
	var turn := atan2(-along.y, along.x)
	var x := -l.half
	while x < l.half:
		var wide := rng.randf_range(0.75, 1.9)
		var mid := x + wide * 0.5
		x += wide * 0.74
		var at := l.at + along * mid + l.up * (l.bend * mid * mid + rng.randf_range(-0.28, 0.16))
		var cell := Vector2i(at.round())
		if gen.tile_at(cell) != WorldGenerator.Tile.OUTCROP and gen.tile_at(Vector2i((at + l.up * 0.4).round())) != WorldGenerator.Tile.OUTCROP:
			continue  # (a road or a pond took this part)
		var foot := gen.land_level(at - l.up * 0.7) * high
		var top := gen.land_level(at + l.up * 0.7) * high
		var tall := maxf(0.35, (top - foot) * rng.randf_range(0.62, 1.25) + 0.12)
		var size := Vector3(wide * 0.86, tall * 1.25, rng.randf_range(0.85, 1.15))
		_put(sets, rng.randi() % BLOCKS, Vector3(at.x - from.x, foot + tall * 0.30, at.y - from.y), Basis.from_euler(Vector3(rng.randf_range(-0.06, 0.06), turn + rng.randf_range(-0.25, 0.25), rng.randf_range(-0.08, 0.08))) * Basis.from_scale(size))
		if rng.randf() < 0.55:  # a lower one leans at its foot
			var by := at - l.up * rng.randf_range(0.42, 0.62) + along * rng.randf_range(-0.6, 0.6)
			var w := rng.randf_range(0.45, 0.85)
			_put(sets, rng.randi() % BLOCKS, Vector3(by.x - from.x, gen.land_level(by) * high + tall * 0.10, by.y - from.y), Basis.from_euler(Vector3(rng.randf_range(-0.2, 0.2), rng.randf() * TAU, rng.randf_range(-0.2, 0.2))) * Basis.from_scale(Vector3(w, tall * rng.randf_range(0.45, 0.8), w)))
		for i in rng.randi_range(1, 4):  # crumbs
			var by := at - l.up * rng.randf_range(0.6, 1.6) + along * rng.randf_range(-0.9, 0.9)
			var w := rng.randf_range(0.10, 0.26)
			_put(sets, BLOCKS + rng.randi() % LOOSE, Vector3(by.x - from.x, gen.land_level(by) * high + w * 0.1, by.y - from.y), Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * w))
		if rng.randf() < 0.5:
			var out := at - l.up * rng.randf_range(0.9, 1.9) + along * rng.randf_range(-0.5, 0.5)
			var s := rng.randf_range(0.3, 0.75)
			_put(sets, BLOCKS + rng.randi() % LOOSE, Vector3(out.x - from.x, gen.land_level(out) * high + s * 0.14, out.y - from.y), Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * s))


func _put(sets: Dictionary, i: int, at: Vector3, basis_: Basis) -> void:
	if not sets.has(i):
		sets[i] = []
	sets[i].append(Transform3D(basis_, at))


func free_chunk(chunk: Vector2i) -> void:
	if _nodes.has(chunk):
		_nodes[chunk].queue_free()
		_nodes.erase(chunk)
