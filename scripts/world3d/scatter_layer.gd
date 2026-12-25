class_name ScatterLayer
extends WorldLayer3D
## Small things that lie and grow about: a few wild flowers in the meadows, mostly in loose patches, and stones the sea has left on the sand.

const CELLS := 64
const PATCH := 7  # cells: flowers stand together in some squares of this size
const FLOWERS := [Color(0.93, 0.92, 0.86), Color(0.90, 0.72, 0.16), Color(0.50, 0.36, 0.72), Color(0.78, 0.22, 0.17)]

static var _meshes: Array[ArrayMesh] = []
static var _stuff: ShaderMaterial

var _jobs := {}  # chunk -> {next, sets}
var _nodes := {}


## A handful of flowers on thin stalks, their colours in their corners.
static func flowers(kind: int) -> ArrayMesh:
	if _meshes.is_empty():
		for k in FLOWERS.size():
			var rng := RandomNumberGenerator.new()
			rng.seed = 5 + k
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for i in 6:
				var a := rng.randf() * TAU
				var foot := Vector3(cos(a), 0.0, sin(a)) * rng.randf_range(0.05, 0.38)
				var top := foot + Vector3(rng.randf_range(-0.05, 0.05), rng.randf_range(0.22, 0.38), rng.randf_range(-0.05, 0.05))
				var side := Vector3(0.7071, 0.0, -0.7071) * 0.012
				_three(st, foot - side, foot + side, top, Color(0.24, 0.38, 0.12))
				for leaf in 2:
					var out := Vector3.FORWARD.rotated(Vector3.UP, rng.randf() * TAU) * 0.10
					_three(st, foot, foot + out * 0.5 + side * 2.0 + Vector3(0, 0.08, 0), foot + out + Vector3(0, 0.13, 0), Color(0.27, 0.42, 0.13))
				var axis := (Vector3(0.45, 1.0, 0.45) + Vector3(rng.randf_range(-0.3, 0.3), 0, rng.randf_range(-0.3, 0.3))).normalized()
				var x := axis.cross(Vector3.FORWARD).normalized()
				var y := axis.cross(x)
				var wide := rng.randf_range(0.050, 0.070)
				var tint: Color = FLOWERS[k] * rng.randf_range(0.88, 1.05)
				for p in 6:
					var b := TAU * p / 6.0
					var c := b + TAU / 7.5
					_three(st, top, top + (x * cos(b) + y * sin(b)) * wide, top + (x * cos(c) + y * sin(c)) * wide, tint)
				for p in 4:
					var b := TAU * p / 4.0
					_three(st, top + axis * 0.014, top + axis * 0.010 + (x * cos(b) + y * sin(b)) * wide * 0.34, top + axis * 0.010 + (x * cos(b + TAU / 4.0) + y * sin(b + TAU / 4.0)) * wide * 0.34, Color(0.74, 0.52, 0.10) if k != 1 else Color(0.45, 0.28, 0.08))
			_meshes.append(st.commit())
	return _meshes[kind]


static func _three(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, tint: Color) -> void:
	for p: Vector3 in [a, b, c]:
		st.set_color(tint)
		st.set_normal(Vector3(0.2, 0.96, 0.2))
		st.add_vertex(p)


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = ShaderMaterial.new()
		_stuff.shader = preload("res://shaders/world3d/shroom.gdshader")
		for p: Array in [["painted", true], ["glow", Vector3.ZERO], ["under", 0.0], ["bend", 1.6], ["cap", 9.0]]:
			_stuff.set_shader_parameter(p[0], p[1])
	return _stuff


func load_chunk(chunk: Vector2i) -> bool:
	var n := world.chunk_size
	var from := chunk * n
	if not _jobs.has(chunk):
		free_chunk(chunk)
		if absi(from.x) > 45000:
			return true
		_jobs[chunk] = {"next": 0, "sets": {}}
	var job: Dictionary = _jobs[chunk]
	for i in range(job.next, job.next + CELLS * 2):
		_cell(from + Vector2i(i % n, i / n), from, job.sets)
	job.next += CELLS * 2
	if job.next < n * n:
		return false
	_jobs.erase(chunk)
	_show(chunk, job.sets)
	return true


func _cell(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var r := gen.cell_random(c, 101)
	if r > 0.16:  # (most cells have nothing: spare the look at them)
		return
	var tile := world.view_tile(c)
	var off := Vector2(gen.cell_random(c, 102), gen.cell_random(c, 103)) - Vector2(0.5, 0.5)
	var size := gen.cell_random(c, 104)
	var turn := Basis(Vector3.UP, size * 71.0)
	var place := Vector2(c) + off
	var at := Vector3(place.x - from.x, _ground(c, place), place.y - from.y)
	if tile == WorldGenerator.Tile.SAND:
		if gen.biome_at(c) != WorldGenerator.Biome.MEADOW:
			return
		var square := gen.cell_random(Vector2i((Vector2(c) / 5.0).floor()), 107)
		if square < 0.26 and r < 0.15:  # dune grass stands in clumps
			_put(sets, ["dune", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.65, 1.15, size)), at - Vector3(0, 0.03, 0)))
		elif square > 0.80 and r < 0.12:  # and stones lie in heaps
			for i in 3:
				var s := lerpf(0.10, 0.62, pow(gen.cell_random(c, 108 + i), 2.2))
				var p := place + Vector2(gen.cell_random(c, 111 + i) - 0.5, gen.cell_random(c, 114 + i) - 0.5) * 1.1
				_put(sets, ["stone", (i + int(r * 9999.0)) % RockLayer.LOOSE], Transform3D(turn.rotated(Vector3.UP, i).scaled(Vector3(s, s * 0.8, s)), Vector3(p.x - from.x, _ground(c, p) + s * 0.05, p.y - from.y)))
		elif r < 0.014:
			_put(sets, ["drift", int(size * 9.0) % 2], Transform3D(turn, at))
		elif r > 0.135:
			_put(sets, ["shell", 0], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.7, 1.3, size)), at))
		return
	if tile != WorldGenerator.Tile.GRASS or gen.biome_at(c) != WorldGenerator.Biome.MEADOW or TerrainArt.town_at(gen, c) != null:
		return
	var square := Vector2i((Vector2(c) / PATCH).floor())
	if r < (0.16 if gen.cell_random(square, 105) < 0.10 else 0.004):
		_put(sets, ["flower", int(gen.cell_random(square, 106) * 3.99)], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.85, 1.25, size)), at))


func _ground(c: Vector2i, place: Vector2) -> float:
	if view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING:
		return view.ground.height_at(place + Vector2(0.5, 0.5))
	return world.generator.land_level(place) * Iso3D.up_of_px(Heights.level_px())


static var _more := {}


## dune: grass bleached by the sun, drift: a branch the sea has thrown up, shell: a few shells.
static func beach(what: String, dice: int) -> Mesh:
	var key := what + str(dice)
	if not _more.has(key):
		var rng := RandomNumberGenerator.new()
		rng.seed = 50 + dice
		var st := SwampKit.start()
		if what == "dune":
			for i in 80:
				var a := rng.randf() * TAU
				var way := Vector3(cos(a), 0.0, sin(a))
				var foot := way * 0.30 * sqrt(rng.randf())
				var high := rng.randf_range(0.45, 1.0)
				var out := way * rng.randf_range(0.10, 0.55) * high + Vector3(0.10, 0, 0.06)
				var side := Vector3(0.7071, 0, -0.7071) * 0.013
				var mid := foot + out * 0.32 + Vector3(0, high * 0.60, 0)
				var c := Color(0.50, 0.52, 0.27).lerp(Color(0.72, 0.64, 0.38), rng.randf())
				SwampKit._leaf(st, [foot - side, foot + side, mid + side, mid - side], [c * 0.5, c * 0.5, c, c], out)
				SwampKit._leaf(st, [mid - side, mid + side, foot + out + Vector3(0, high * 0.93, 0)], [c, c, c * 1.15], out)
		elif what == "drift":
			SwampKit._limb(st, Vector3(-0.8, 0.07, 0), Vector3(1, 0.03, 0.12), 1.8, 0.085, 2, rng)
		else:
			for i in 3:
				var at := Vector3(rng.randf_range(-0.4, 0.4), 0.01, rng.randf_range(-0.4, 0.4))
				var turn := rng.randf() * TAU
				var wide := rng.randf_range(0.035, 0.06)
				var c := Color(0.93, 0.86, 0.78).lerp(Color(0.86, 0.62, 0.52), rng.randf())
				for k in 6:
					var b := turn + k * 0.42
					SwampKit._leaf(st, [at, at + Vector3(cos(b), 0.12, sin(b)) * wide, at + Vector3(cos(b + 0.42), 0.12, sin(b + 0.42)) * wide], [c * 0.7, c, c * 0.92 if k % 2 else c], Vector3.UP)
		_more[key] = st.commit()
	return _more[key]


static func _put(sets: Dictionary, what: Array, at: Transform3D) -> void:
	if not sets.has(what):
		sets[what] = []
	sets[what].append(at)


func _show(chunk: Vector2i, sets: Dictionary) -> void:
	if sets.is_empty():
		return
	var node := Node3D.new()
	node.position = Iso3D.place(chunk * world.chunk_size, 0.0)
	for what: Array in sets:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		var stony: bool = what[0] == "stone" or what[0] == "drift"
		mm.mesh = flowers(what[1]) if what[0] == "flower" else (RockLayer.stones()[RockLayer.BLOCKS + what[1]] if what[0] == "stone" else beach(what[0], what[1]))
		mm.instance_count = sets[what].size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, sets[what][i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = RockLayer.stuff() if stony else stuff()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if stony or what[0] == "dune" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(mi)
	add_child(node)
	_nodes[chunk] = node


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	if _nodes.has(chunk):
		_nodes[chunk].queue_free()
		_nodes.erase(chunk)


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)
