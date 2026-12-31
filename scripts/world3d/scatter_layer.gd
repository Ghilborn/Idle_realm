class_name ScatterLayer
extends WorldLayer3D
## Small things that lie and grow about: a few wild flowers in the meadows, mostly in loose patches, and stones the sea has left on the sand.
## In the desert, sparsely and only on the floor between two dunes: the owner's skull, bones, rocks, dry branches and grass.

const CELLS := 64
const PATCH := 7  # cells: flowers stand together in some squares of this size
const FLOWERS := [Color(0.93, 0.92, 0.86), Color(0.90, 0.72, 0.16), Color(0.50, 0.36, 0.72), Color(0.78, 0.22, 0.17)]

static var _meshes: Array[ArrayMesh] = []
static var _stuff: ShaderMaterial
static var _bleached: ShaderMaterial

var _jobs := {}  # chunk -> {next, sets}
var _drawn := InPicture.new()


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_drawn)
	SetLibrary.ask(["models_out"] as Array[String])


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
	if gen.biome_at(c) == WorldGenerator.Biome.DESERT:
		if OasisLayer.wanted() and (OasisLayer.is_green(gen, c) or OasisLayer.in_camp(gen, c) or OasisLayer.lies(gen, c) != ""):
			return
		if (tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.SAND) and debris_at(gen, c):  # (bare desert is GRASS to the game)
			_debris(c, from, sets)
		return
	if tile == WorldGenerator.Tile.SAND:
		if TerrainArt.field_tile(gen, c) != TerrainArt.NONE:  # (a ploughed field is kept clean)
			return
		if gen.biome_at(c) != WorldGenerator.Biome.MEADOW:
			return
		if LandBrooks.to_sea() and gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.at(c) > 0:  # (a river washes it clean)
			return
		var square := gen.cell_random(Vector2i((Vector2(c) / 5.0).floor()), 107)
		if square < 0.26 and r < 0.15:  # dune grass stands in clumps
			_put(sets, ["dune", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.65, 1.15, size)), at - Vector3(0, 0.03, 0)))
		elif square > 0.80 and r < 0.12:  # and stones lie in heaps
			for i in 3:
				var s := lerpf(0.10, 0.62, pow(gen.cell_random(c, 108 + i), 2.2))
				var p := place + Vector2(gen.cell_random(c, 111 + i) - 0.5, gen.cell_random(c, 114 + i) - 0.5) * 1.1
				_put(sets, ["stone", (i + int(r * 9999.0)) % RockLayer.LOOSE], Transform3D(turn.rotated(Vector3.UP, i).scaled(Vector3(s, s * 0.8, s)), Vector3(p.x - from.x, _ground(c, p) + s * 0.05, p.y - from.y)))
		elif r < 0.014 and not Water3D.surf():  # (else StrandLayer lays bleached trunks)
			_put(sets, ["drift", int(size * 9.0) % 2], Transform3D(turn, at))
		elif r > 0.135:
			_put(sets, ["shell", 0], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.7, 1.3, size)), at))
		return
	if tile != WorldGenerator.Tile.GRASS or gen.biome_at(c) != WorldGenerator.Biome.MEADOW or TerrainArt.town_at(gen, c) != null:
		return
	var square := Vector2i((Vector2(c) / PATCH).floor())
	if r < (0.16 if gen.cell_random(square, 105) < 0.10 else 0.004):
		_put(sets, ["flower", int(gen.cell_random(square, 106) * 3.99)], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.85, 1.25, size)), at))


const GROUP := 11  # cells: what lies in the desert lies in groups, in one of three squares of this size


func _debris(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var r := gen.cell_random(c, 123)
	var size := gen.cell_random(c, 104)
	var place := Vector2(c) + Vector2(gen.cell_random(c, 102), gen.cell_random(c, 103)) - Vector2(0.5, 0.5)
	var turn := Basis(Vector3.UP, size * 71.0)
	var at := Vector3(place.x - from.x, _ground(c, place), place.y - from.y)
	if r < 0.035:
		_put(sets, ["skull", 0], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.75, 1.05, size)), at - Vector3(0, 0.05, 0)))
	elif r < 0.05:
		_put(sets, ["ribs", 0], Transform3D(turn, at))
	elif r < 0.08:
		_put(sets, ["bones", int(size * 9.0) % 2], Transform3D(turn, at))
	elif r < 0.30:
		for i in 1 + int(r * 100.0) % 3:  # (one, or a big one with what has broken off; these rocks have no backs: always their face to the camera)
			var s := lerpf(0.26, 0.55, size) * (1.0 if i == 0 else lerpf(0.28, 0.5, gen.cell_random(c, 124 + i)))
			var p := place + Vector2.from_angle(size * 40.0 + i * 2.1) * (0.0 if i == 0 else 0.75)
			_put(sets, [["mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_boulder_d"][(i + int(size * 99.0)) % 4], 0],
				Transform3D(Basis(Vector3.UP, PI * 0.25 + (gen.cell_random(c, 127 + i) - 0.5) * 0.7).scaled(Vector3.ONE * s), Vector3(p.x - from.x, _ground(c, p) - 0.12 * s, p.y - from.y)))
	elif r < 0.36:
		_put(sets, ["drift", int(size * 9.0) % 2], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.6, 0.95, size)), at))
	else:
		_put(sets, ["dry" if OasisLayer.wanted() else "dune", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.35, 0.65, size)), at - Vector3(0, 0.03, 0)))


## Does something lie on this cell of the desert?
static func debris_at(gen: WorldGenerator, c: Vector2i) -> bool:
	if gen.cell_random(c, 101) > 0.07 or gen.desert_dunes == null:
		return false
	var square := Vector2i((Vector2(c) / GROUP).floor())
	var heart := (Vector2(square) + Vector2(gen.cell_random(square, 121), gen.cell_random(square, 122)) * 0.5 + Vector2(0.25, 0.25)) * GROUP
	return gen.cell_random(square, 120) < 0.45 and Vector2(c).distance_to(heart) < 4.5 and foot_of_dune(gen, c) and TerrainArt.town_at(gen, c) == null


## Is this the floor between two dunes: low itself, with a crest not far off?
static func foot_of_dune(gen: WorldGenerator, c: Vector2i) -> bool:
	var own := gen.desert_dunes.dune_height(Vector2(c))
	if own > 0.55:
		return false
	for d: Vector2 in [Vector2(-3, 0), Vector2(-5, 0), Vector2(4, 0), Vector2(7, 0), Vector2(0, -4), Vector2(0, 4)]:
		if gen.desert_dunes.dune_height(Vector2(c) + d) - own > 0.8:
			return true
	return false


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
		if what == "dune" or what == "dry":  # (dry: small tufts out in the desert, with blades broad enough to be seen at that size)
			for i in 80 if what == "dune" else 44:
				var a := rng.randf() * TAU
				var way := Vector3(cos(a), 0.0, sin(a))
				var foot := way * 0.30 * sqrt(rng.randf())
				var high := rng.randf_range(0.45, 1.0)
				var out := way * rng.randf_range(0.10, 0.55) * high + Vector3(0.10, 0, 0.06)
				var side := Vector3(0.7071, 0, -0.7071) * 0.013 if what == "dune" else Vector3(cos(i * 2.4), 0, sin(i * 2.4)) * 0.034  # (some stand across the picture however the tuft is turned)
				var mid := foot + out * 0.32 + Vector3(0, high * 0.60, 0)
				var c := Color(0.50, 0.52, 0.27).lerp(Color(0.72, 0.64, 0.38), rng.randf())
				SwampKit._leaf(st, [foot - side, foot + side, mid + side, mid - side], [c * 0.5, c * 0.5, c, c], out)
				SwampKit._leaf(st, [mid - side, mid + side, foot + out + Vector3(0, high * 0.93, 0)], [c, c, c * 1.15], out)
		elif what == "ribs":
			_ribs(st, rng)
		elif what == "bones":
			for i in 3:
				var a := rng.randf() * TAU
				var foot := Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.1, 0.4) + Vector3(0, 0.035, 0)
				var way := Vector3(cos(a * 3.0 + i), 0.0, sin(a * 3.0 + i)) * rng.randf_range(0.16, 0.30)
				_bone(st, [foot - way, foot - way * 0.8, foot + way * 0.1 + Vector3(0, 0.02, 0), foot + way * 0.8, foot + way], [0.055, 0.034, 0.026, 0.034, 0.058])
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


## What is left of some big animal, half under the sand: its spine and the ribs that still stand, no two alike.
static func _ribs(st: SurfaceTool, rng: RandomNumberGenerator) -> void:
	var spine: Array = []
	var thick: Array = []
	for i in 12:
		var t := i / 11.0
		spine.append(Vector3(lerpf(-0.95, 1.05, t), 0.10 * sin(t * PI) - 0.03, 0.10 * sin(t * 4.0)))
		thick.append((0.085 if i % 2 else 0.055) * (1.0 - 0.55 * t))
	_bone(st, spine, thick)
	for i in 7:
		var t := i / 6.0
		var foot: Vector3 = spine[1 + i]
		var high := lerpf(0.62, 0.34, absf(t - 0.35) * 1.4)
		for side: float in [-1.0, 1.0]:
			var whole := 1.0 if rng.randf() < 0.6 else rng.randf_range(0.35, 0.7)  # (some have broken off)
			var line: Array = []
			var round_: Array = []
			for k in 6:
				var w := k / 5.0 * whole * 2.5
				line.append(foot + Vector3(-0.10 * w + rng.randf_range(-0.01, 0.01), sin(w) * high, side * (1.0 - cos(w)) * high * 0.62))
				round_.append(lerpf(0.050, 0.024, k / 5.0))
			_bone(st, line, round_)


## A bleached bone along a line, smooth and round, so thick at each of its points.
static func _bone(st: SurfaceTool, line: Array, thick: Array) -> void:
	const SIDES := 6
	for i in line.size() - 1:
		for k in SIDES:
			for v: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
				var j: int = i + v[0]
				var d: Vector3 = (line[mini(j + 1, line.size() - 1)] - line[maxi(j - 1, 0)]).normalized()
				var a := d.cross(Vector3.UP if absf(d.y) < 0.8 else Vector3.RIGHT).normalized()
				var w: float = TAU * (k + v[1]) / SIDES
				var n := a * cos(w) + d.cross(a) * sin(w)
				var at: Vector3 = line[j] + n * float(thick[j])
				var c := Color(0.70, 0.62, 0.48) * lerpf(0.55, 1.0, clampf(at.y * 5.0 + 0.3, 0.0, 1.0))
				c.a = 27.5 / 64.0
				st.set_color(c)
				st.set_normal(n)
				st.set_uv(Vector2(float(k + v[1]) / SIDES * 0.3, at.x * 0.8 + at.y))
				st.add_vertex(at)


static func _put(sets: Dictionary, what: Array, at: Transform3D) -> void:
	if not sets.has(what):
		sets[what] = []
	sets[what].append(at)


func _show(chunk: Vector2i, sets: Dictionary) -> void:
	for what: Array in sets:
		if what[0] == "skull":
			if _bleached == null:
				_bleached = SetLibrary.painted(SetLibrary.set_material("models_out"))
			_drawn.add(chunk, chunk * world.chunk_size, "skull", Pieces3D.mesh_of("de_skull"), _bleached, true, sets[what])
			continue
		if (what[0] as String).begins_with("mk_"):  # the rocks of the mountains, in the hue of sandstone
			var more := PackedFloat32Array()
			for t: Transform3D in sets[what]:
				more.append_array([1.0, 1.0, 1.0, 1.0, t.origin.y, posmod(hash(t.origin), 100) / 100.0, 1.0, 16.0])
			_drawn.add(chunk, chunk * world.chunk_size, what[0], Mountains3D.mesh_of(what[0]), Mountains3D.stuff(), true, sets[what], more)
			continue
		var stony: bool = what[0] in ["stone", "drift", "ribs", "bones"]
		var mesh: Mesh = flowers(what[1]) if what[0] == "flower" else (RockLayer.stones()[RockLayer.BLOCKS + what[1]] if what[0] == "stone" else beach(what[0], what[1]))
		_drawn.add(chunk, chunk * world.chunk_size, what[0], mesh, RockLayer.stuff() if stony else stuff(), stony or what[0] == "dune" or what[0] == "dry", sets[what])


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	_drawn.drop(chunk)


func shift(by: Vector3) -> void:
	super(by)
	_drawn.again()


func step(_delta: float) -> void:
	if view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_drawn.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)
