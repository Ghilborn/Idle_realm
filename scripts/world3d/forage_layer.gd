extends WorldLayer3D
## The wild plants that are gathered by hand (Foraging, S4-11), one node each; what was just picked is gone until it has grown again.
## data/world3d/things.json `forage` says which piece stands for which plant; a plant without one is not shown.

const LOOK_AGAIN := 1.0  # seconds

var _here := {}  # chunk -> Array of [cell, node]
var _wait := 0.0


func load_chunk(chunk: Vector2i) -> bool:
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
		var it := PieceLayer.piece(list[id][0], Iso3D.place(cell, 0.0), dice % 360, float(list[id][1]) * (0.88 + 0.24 * (dice / 360 % 100) / 100.0))
		it.position.y = _foot(cell)
		it.visible = world.resources.available(cell, world.resources.last_now)
		var size := it.mesh.get_aabb().size
		var dark := MeshInstance3D.new()
		dark.mesh = PieceLayer.flat()
		dark.material_override = PieceLayer.spot()
		dark.scale = Vector3(size.x + 0.3, 1.0, size.z + 0.3)
		dark.position.y = PieceLayer.LIFT
		dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		it.add_child(dark)
		add_child(it)
		made.append([cell, it])
	if not made.is_empty():
		_here[chunk] = made
	return true


func free_chunk(chunk: Vector2i) -> void:
	for m: Array in _here.get(chunk, []):
		(m[1] as Node3D).queue_free()
	_here.erase(chunk)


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
			(m[1] as Node3D).position.y = _foot(m[0])  # (the ground may have come after it)


func _foot(cell: Vector2i) -> float:
	return view.foot_at(Vector2(cell) + Vector2(0.5, 0.5)) if view != null else 0.0
