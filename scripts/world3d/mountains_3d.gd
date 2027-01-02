class_name Mountains3D
extends WorldLayer3D
## The mountains of the 3D view (docs/plans/world_rebuild, S5-07), version 6, approved by the owner on 2026-12-27; --mountains3d=0: without them.
## The game's own mountain (Tile.ROCK, the depth and the height of scripts/world/mountains.gd) becomes separate rocks with gaps between them:
## boulders and rubble in the meadow at its foot, outcrops and spruces, then buttresses, and peaks behind. Under and between them the ground climbs
## as bare rock (rise() goes into Ground3D's land). In the desert the same rocks have the hue of sandstone, and no moss and no trees.
## Pieces: tools/world3d/pieces/rock_kit.py; their backs are open, so they are turned from the camera by 20 degrees at most.
## No rock covers ground where somebody can walk: a crest rises no higher than the camera's own line from the mountain's far edge (data,
## "behind"), and every foot stands on cells of rock. Numbers: data/world3d/mountains.json.

const FILE := "res://data/world3d/mountains.json"
const KIT := "res://assets/world3d/pieces/mk_kit.json"
const FAR_BACK := 34  # cells: so far behind a place its far edge is looked for
const BLOCK := 16
const NICHE := Vector2i(3, 2)  # cells to each side of a mouth, and behind it, where the mountain stands back for the mouth's own rocks
const FULL := 5.0  # cells: further in, the rock between the pieces is drawn in squares of a cell, before that of half a cell
const FAR_IN := 34  # cells inside the rock from which it climbs no more
const MOVE := 1.0  # units the camera may go before it is chosen again what to draw
const MARGIN := 0.4
const FAR_VIEW := 24.0  # units high the picture is from which the far meshes do
const DOWN := 1.2247449  # so many units further back on the ground, along x and along z, the camera sees past a point one unit up
const ACROSS := Vector2(0.70710678, -0.70710678)
const NEAR := Vector2(0.70710678, 0.70710678)  # towards the camera on the ground
const MIRROR := "~"  # behind a piece's name: the same turned left to right
const SPRUCE := "tr_spruce_a"
const SHAPE := 0.25  # units: how finely a rock's shape in the picture is known
const LOW := 0.9  # units: what is no higher throws no shadow (it would cost a draw for each kind)
const TURN := 0.33  # the most a rock is turned (its back is open), 19 degrees
const TILE := WorldGenerator.Tile

static var on := -1
static var _cfg := {}
static var _kit := {}
static var _stuff: ShaderMaterial
static var _plain: ShaderMaterial
static var _dark: ShaderMaterial  # what throws the shadows
static var _needles: ShaderMaterial
static var _cut: ShaderMaterial  # rocks that somebody has dug into (MinedHollows)
static var _card: ShaderMaterial  # what fell out of it, on the ground
static var _turned := {}  # name -> the mirrored mesh

var _rock := {}  # cell -> bool
var _run := {}  # cell -> how many cells of rock lie behind it along the camera's line
var _deep := {}  # half cell -> how far inside the rock (cells), pushed about by ridges
var _blocks := {}  # square of BLOCK cells -> how far each lies from open ground
var _rise := {}  # half cell -> units
var _sites := {}  # [which grid, x, y] -> what stands there ({} = nothing)
var _chunks := {}  # chunk -> Array of [piece, Transform3D, foot, dice, screen frame, its height, how much of it is desert (eighths)]
var _many := {}  # piece -> MultiMeshInstance3D
var _throws := {}  # piece -> MultiMeshInstance3D: its shadow, thrown by the far mesh
var _cuts := {}  # piece -> MultiMeshInstance3D: those with a hollow in them
var _hollows: MinedHollows
var _spill: MeshInstance3D
var _backs := {}  # chunk -> MeshInstance3D: the rock between the pieces
var _wander := FastNoiseLite.new()
var _seen := Vector3.INF
var _dirty := false


static func wanted() -> bool:
	if on < 0:
		on = int(not "--mountains3d=0" in OS.get_cmdline_user_args())
	return on == 1


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


## Of each rock: its triangles near and far with their limits, and the box it fills. Reckoned from its mesh: `hides`, the points that reach furthest
## up in the picture, and `feet`, the outline of what stands on the ground (a peak's hangs over it and is sunk by its `low`).
static func kit() -> Dictionary:
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
		for id: String in _kit:
			_measure(_kit[id], Pieces3D.mesh_of(id).surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
			_draw_shape(_kit[id], mesh_of(id, true).surface_get_arrays(0))
	return _kit


static func _measure(k: Dictionary, v: PackedVector3Array) -> void:
	const N := 10
	var wide := float(k.high[0]) - float(k.low[0])
	var up: Array[Vector3] = []
	var most: Array[float] = []
	var feet: Array[Vector3] = []
	var far: Array[float] = []
	for i in N:
		up.append(Vector3.ZERO)
		most.append(-INF)
		feet.append(Vector3.ZERO)
		far.append(-1.0)
	for p in v:
		var i := clampi(int((p.x - float(k.low[0])) / wide * N), 0, N - 1)
		var reach := p.y * 0.8660254 - p.z * 0.5
		if reach > most[i]:
			most[i] = reach
			up[i] = p
		if p.y < maxf(float(k.low[1]), 0.0) + 0.7:
			var r := Vector2(p.x, p.z).length()
			i = posmod(int(floor(atan2(p.x, p.z) / TAU * N)), N)
			if r > far[i]:
				far[i] = r
				feet[i] = p
	k["hides"] = up.filter(func(p: Vector3) -> bool: return p != Vector3.ZERO)
	k["feet"] = feet.filter(func(p: Vector3) -> bool: return p != Vector3.ZERO)


func setup(the_view: World3DView) -> void:
	super(the_view)
	ready_noise()
	if MinedHollows.wanted():
		_hollows = MinedHollows.new(self)
		stuff()
		_spill = MeshInstance3D.new()
		_spill.material_override = _card
		_spill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_spill)


func ready_noise() -> void:
	_wander.seed = 4711
	_wander.frequency = 1.0 / float(cfg().wander[1])
	_wander.fractal_octaves = 3


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = Ground3D.make_material().duplicate()
		_stuff.shader = preload("res://shaders/world3d/rock_kit.gdshader")
		_stuff.set_shader_parameter("rock_n", load("res://assets/world3d/pieces/mk_rock_n.png"))
		_stuff.set_shader_parameter("rock_c", load("res://assets/world3d/pieces/mk_rock_c.png"))
		_stuff.set_shader_parameter("grain", load("res://assets/world3d/pieces/mk_grain.png"))
		_stuff.set_shader_parameter("stone_hue", DesertCity.hue())
		_dark = _stuff.duplicate()
		_dark.set_shader_parameter("inward", float(cfg().shadow_inward))
		if MinedHollows.wanted():
			_cut = _dug_stuff("#define HOLLOW")
			_card = _dug_stuff("#define HOLLOW\n#define CARD")
		_plain = Ground3D.make_material().duplicate()
		_plain.shader = preload("res://shaders/world3d/mountain3d.gdshader")
		_plain.set_shader_parameter("grain", load("res://assets/world3d/pieces/mo_grain.png"))
		_plain.set_shader_parameter("plain", true)
		_plain.set_shader_parameter("stone_hue", DesertCity.hue())
		_needles = Conifer3D.material().duplicate()
		var c: Array = cfg().spruce_tint
		_needles.set_shader_parameter("dye", Vector3(c[0], c[1], c[2]))
		_needles.set_shader_parameter("own", 1.0)
	return _stuff


static func _dug_stuff(what: String) -> ShaderMaterial:
	var s := Shader.new()
	s.code = _stuff.shader.code.replace("shader_type spatial;", "shader_type spatial;\n" + what)
	var m: ShaderMaterial = _stuff.duplicate()
	m.shader = s
	m.set_shader_parameter("dig_n", load("res://assets/world3d/pieces/mh_dig_n.png"))
	m.set_shader_parameter("dig_c", load("res://assets/world3d/pieces/mh_dig_c.png"))
	return m


static func plain_stuff() -> ShaderMaterial:
	stuff()
	return _plain


## The mesh of a piece, also of a mirrored one.
static func mesh_of(id: String, far := false) -> Mesh:
	if id.begins_with("tr_"):
		return Pieces3D.mesh_of(id, int(far))
	var file := id.trim_suffix(MIRROR)
	if far and ResourceLoader.exists(Pieces3D.FILES % (file + "_lo")):
		file += "_lo"
	if not id.ends_with(MIRROR):
		return Pieces3D.mesh_of(file)
	if not _turned.has(file):
		var a := Pieces3D.mesh_of(file).surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for i in v.size():
			v[i].x = -v[i].x
			n[i].x = -n[i].x
		for i in range(0, idx.size(), 3):
			var k := idx[i]
			idx[i] = idx[i + 1]
			idx[i + 1] = k
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		b[Mesh.ARRAY_VERTEX] = v
		b[Mesh.ARRAY_NORMAL] = n
		b[Mesh.ARRAY_TEX_UV] = a[Mesh.ARRAY_TEX_UV]
		b[Mesh.ARRAY_INDEX] = idx
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
		_turned[file] = m
	return _turned[file]


# --- the shape -----------------------------------------------------------------------------------------------------

func is_rock(cell: Vector2i) -> bool:
	if not _rock.has(cell):
		_rock[cell] = not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell) and world.generator.tile_at(cell) == TILE.ROCK \
			and world.generator.quarry_at(cell).is_empty() and not _in_niche(cell)
	return _rock[cell]


## The rocks of a cave or a mine (the thing that stands on its cell) sit in a niche of the mountain: there it stands back.
func _in_niche(cell: Vector2i) -> bool:
	var pois := world.generator.pois
	if pois == null:
		return false
	for d: Vector2i in [Vector2i(-3, 0), Vector2i(3, 2)]:
		var p := pois.poi_in_region(pois.region_of(cell + d))
		if not p.is_empty() and (p.type == "cave" or p.type == "mine"):
			var off: Vector2i = cell - (p.center as Vector2i)
			if absi(off.x) <= NICHE.x and off.y >= -NICHE.y and off.y <= 0:
				return true
	return false


func _behind(cell: Vector2i) -> int:
	var n := 0
	while n < FAR_BACK and is_rock(cell - Vector2i(n, n)):
		n += 1
		if _run.has(cell - Vector2i(n, n)):
			n += int(_run[cell - Vector2i(n, n)])
			break
	_run[cell] = mini(n, FAR_BACK)
	return _run[cell]


## How far a cell's middle is from the nearest open ground, in cells (up to FAR_IN), worked out for squares of BLOCK cells at a time.
func _from_edge(cell: Vector2i) -> float:
	var block := Vector2i(cell.x >> 4, cell.y >> 4)
	if not _blocks.has(block):
		const W := BLOCK + FAR_IN * 2
		var first := block * BLOCK - Vector2i.ONE * FAR_IN
		var d := PackedFloat32Array()
		d.resize(W * W)
		for y in W:
			for x in W:
				d[y * W + x] = float(FAR_IN) if is_rock(first + Vector2i(x, y)) else 0.0
		for y in range(1, W):  # there and back (Borgefors' chamfer: within 4% of the true distance)
			for x in range(1, W - 1):
				var i := y * W + x
				if d[i] > 0.0:
					d[i] = minf(d[i], minf(minf(d[i - 1], d[i - W]) + 0.96, minf(d[i - W - 1], d[i - W + 1]) + 1.36))
		for y in range(W - 2, -1, -1):
			for x in range(W - 2, 0, -1):
				var i := y * W + x
				if d[i] > 0.0:
					d[i] = minf(d[i], minf(minf(d[i + 1], d[i + W]) + 0.96, minf(d[i + W - 1], d[i + W + 1]) + 1.36))
		var own := PackedFloat32Array()
		for y in BLOCK:
			own.append_array(d.slice((y + FAR_IN) * W + FAR_IN, (y + FAR_IN) * W + FAR_IN + BLOCK))
		_blocks[block] = own
	return _blocks[block][(cell.y & 15) * BLOCK + (cell.x & 15)]


## How many cells a place (half cells) lies inside the rock, as the cliffs see it: pushed about by the mountain's own ridges and a drift.
func _depth(p: Vector2i) -> float:
	if not _deep.has(p):
		var d := 0.0
		for c: Vector2i in [Vector2i((p.x - 1) >> 1, (p.y - 1) >> 1), Vector2i(p.x >> 1, (p.y - 1) >> 1), Vector2i((p.x - 1) >> 1, p.y >> 1), Vector2i(p.x >> 1, p.y >> 1)]:
			d += _from_edge(c) * 0.25
		if d > 0.6:
			var m := world.generator.mountains
			var at := Vector2(p) * 0.5 - Vector2(0.5, 0.5)  # (cells are asked at their middle)
			var more := _wander.get_noise_2dv(at) * float(cfg().wander[0])
			var f := m.field(at.x, at.y) - m.threshold
			var plain := (m.cliff * pow(smoothstep(0.0, 0.025, f), 0.8) + m.rise * pow(clampf(f / m.core_span, 0.0, 1.0), 0.85)) * 1.03
			more += clampf((m.height(at.x, at.y) - plain) / Iso3D.PX_UP, -4.0, 4.0) * float(cfg().ridges)
			d += more * smoothstep(1.0, 5.0, d)
		_deep[p] = d
	return _deep[p]


## Units that the rock under the crags lies over the plain. `p`: half cells, as Ground3D has them (cell (x, y) reaches from 2x to 2x + 2).
func rise_at(p: Vector2i) -> float:
	if _rise.has(p):
		return _rise[p]
	var h := 0.0
	var back := 1 << 20
	for c: Vector2i in [Vector2i((p.x - 1) >> 1, (p.y - 1) >> 1), Vector2i(p.x >> 1, (p.y - 1) >> 1), Vector2i((p.x - 1) >> 1, p.y >> 1), Vector2i(p.x >> 1, p.y >> 1)]:
		if not is_rock(c):
			back = 0
			break
		back = mini(back, _back_of(c))
	var apron: float = cfg().apron
	if back > 0 and _depth(p) > apron:
		h = (_depth(p) - apron) * float(cfg().climb) * (1.0 + 0.55 * _wander.get_noise_2dv(Vector2(p) * 0.35 + Vector2(90, 0)))
		h = maxf(minf(h, back * float(cfg().behind) * 0.55), 0.0)
	_rise[p] = h
	return h


func _back_of(cell: Vector2i) -> int:
	return int(_run[cell]) if _run.has(cell) else _behind(cell)


## Units that something may stand up at a place before it hides open ground behind the mountain (looked for no further than `most`).
func allowed(at: Vector2, most: float) -> float:
	var c := Vector2i(at.floor())
	var f := at - at.floor()  # to the next cell behind, along x and along y
	var gone := 0.0
	var far := most / float(cfg().behind)
	while is_rock(c):
		if gone >= far:
			return most
		var d := minf(f.x, f.y)
		gone += d
		f -= Vector2(d, d)
		if f.x <= 0.0:
			f.x += 1.0
			c.x -= 1
		if f.y <= 0.0:
			f.y += 1.0
			c.y -= 1
	return gone * float(cfg().behind)


## The same between the half cells.
func rise(place: Vector2) -> float:
	var q := place * 2.0
	var i := Vector2i(q.floor())
	var f := q - q.floor()
	return lerpf(lerpf(rise_at(i), rise_at(i + Vector2i(1, 0)), f.x), lerpf(rise_at(i + Vector2i(0, 1)), rise_at(i + Vector2i.ONE), f.x), f.y)


## Does a cell of rock belong to the meadow at the foot, where grass goes on between the boulders?
func is_ledge(cell: Vector2i) -> bool:
	return is_rock(cell) and rise_at(cell * 2 + Vector2i.ONE) < 0.25


## Is it the climbing rock itself?
func is_steep(cell: Vector2i) -> bool:
	return is_rock(cell) and not is_ledge(cell)


# --- what stands where ---------------------------------------------------------------------------------------------
# Three grids that lie as the picture does (across it, and away from the camera): the crags, closer the small things of the foot, and closest
# what fills the gaps: a rock wherever the bare slope would still be seen between the others.
const CRAGS := 0
const FOOT := 1
const GAPS := 2

func _step_of(grid: int) -> Vector2:
	var s: Array = [cfg().crags, cfg().foot, cfg().gaps][grid].apart
	return Vector2(s[0], s[1])


func _site_of(at: Vector2, grid: int) -> Vector2i:
	var s := _step_of(grid)
	var y := roundi(at.dot(NEAR) / s.y)
	return Vector2i(roundi(at.dot(ACROSS) / s.x - (0.5 if y & 1 else 0.0)), y)


## What stands at a site: {at, list: [[piece, transform, foot, dice]]}, or {}.
func _site(x: int, y: int, grid: int) -> Dictionary:
	var key := Vector3i(x, y, grid)
	var foot := grid == FOOT
	if _sites.has(key):
		return _sites[key]
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([x, y, grid, world.generator.world_seed])
	var s := _step_of(grid)
	var at := ACROSS * (x + (0.5 if y & 1 else 0.0) + rng.randf_range(-0.30, 0.30) * (1.0 if foot else 0.6 if grid == CRAGS else 0.2)) * s.x + NEAR * (y + rng.randf_range(-0.28, 0.28) * (1.0 if grid != GAPS else 0.3)) * s.y
	var out := {}
	if is_rock(Vector2i(at.floor())):
		var deep := _deep_at(at)
		out = {"at": at, "list": []}
		if foot:
			_at_foot(at, deep, rng, out.list)
		elif grid == GAPS:
			_fill(at, Vector2i(x, y), rng, out.list)
		else:
			_crag(at, deep, rng, out.list)
	elif foot and rng.randf() < float(cfg().strewn[0]) and is_rock(Vector2i((at - NEAR * float(cfg().strewn[1])).floor())) and world.generator.tile_at(Vector2i(at.floor())) in [TILE.GRASS, TILE.TALL_GRASS, TILE.SAND]:
		out = {"at": at, "list": []}  # (a small stone that rolled out into the grass: nobody is stopped by it)
		var id: String = ["mk_boulder_c", "mk_boulder_d", "mk_rubble_a"][rng.randi() % 3]
		var basis := Basis(Vector3.UP, PI * 0.25 + rng.randf_range(-TURN, TURN)) * Basis.from_scale(Vector3.ONE * rng.randf_range(0.40, 0.75))
		out.list.append([id, Transform3D(basis, Vector3(at.x, _ground(at), at.y)), _ground(at), rng.randf()])
	_sites[key] = out
	return out


func _deep_at(at: Vector2) -> float:
	var q := at * 2.0
	var i := Vector2i(q.floor())
	var f := q - q.floor()
	return lerpf(lerpf(_depth(i), _depth(i + Vector2i(1, 0)), f.x), lerpf(_depth(i + Vector2i(0, 1)), _depth(i + Vector2i.ONE), f.x), f.y)


## The way down the mountain at a place, turned half towards the camera: a face looks there.
func _face(at: Vector2, rng: RandomNumberGenerator) -> float:
	const D := 1.5
	var out := -Vector2(_deep_at(at + Vector2(D, 0)) - _deep_at(at - Vector2(D, 0)), _deep_at(at + Vector2(0, D)) - _deep_at(at - Vector2(0, D)))
	var off := 0.0
	if out.length() > 0.2:
		off = wrapf(atan2(out.x, out.y) - PI * 0.25, -PI, PI)
		off = clampf(off, -1.6, 1.6) * clampf((PI - absf(off)) / 1.2, 0.0, 1.0)
	return PI * 0.25 + clampf(clampf(off * 0.25, -0.24, 0.24) + rng.randf_range(-0.16, 0.16), -TURN, TURN)


## A buttress, a peak or an outcrop: the highest there is room for here, as deep as it lies in the mountain.
func _crag(at: Vector2, deep: float, rng: RandomNumberGenerator, list: Array) -> void:
	var c: Dictionary = cfg().crags
	if deep < float(c.from):
		return
	var turn := _face(at, rng)
	var room := allowed(at - NEAR * 1.0, 20.0)
	for k: Array in c.pieces:  # [piece, so deep inside, so much room, share, least and most scale]
		if deep >= float(k[1]) and room >= float(k[2]) and rng.randf() < float(k[3]) and _stand(k[0], at, rng.randf_range(k[4], k[5]), turn, rng, list):
			break
	if list.is_empty() and not _stand("mk_boulder_b", at, rng.randf_range(1.9, 2.5), turn, rng, list):  # (no room for so much: something low, so that the slope is nowhere bare)
		_stand("mk_outcrop_a", at - NEAR * 1.2, 0.6, turn, rng, list)
	if rng.randf() < float(cfg().grow.high) and not _dry(at):
		_spruce(at + NEAR * rng.randf_range(2.0, 3.4) + ACROSS * rng.randf_range(-3.0, 3.0), rng, list)


func _at_foot(at: Vector2, deep: float, rng: RandomNumberGenerator, list: Array) -> void:
	var f: Dictionary = cfg().foot
	var cell := Vector2i(at.floor())
	if deep < 3.2 and (_in_niche(cell + Vector2i(1, 1)) or _in_niche(cell + Vector2i(2, 2)) or _in_niche(cell + Vector2i(2, 0)) or _in_niche(cell - Vector2i(2, 0))):
		_stand("mk_outcrop_a", at, rng.randf_range(0.5, 0.8), _face(at, rng), rng, list)  # (the mountain closes round the rocks of a mouth)
		return
	if deep > float(f.to):
		return
	if absf(deep - float(cfg().apron) - 0.5) < 1.0 and rng.randf() < float(f.edge[0]):  # (along the line where the bare rock begins)
		if _stand("mk_outcrop_a", at, rng.randf_range(f.edge[1], f.edge[2]), _face(at, rng), rng, list):
			return
	var pick := rng.randf()
	for k: Array in f.pieces:
		pick -= float(k[1])
		if pick >= 0.0:
			continue
		if k[0] == SPRUCE:
			if not _dry(at):
				_spruce(at, rng, list)
		else:
			_stand(k[0], at, rng.randf_range(k[2], k[3]), PI * 0.25 + rng.randf_range(-TURN, TURN), rng, list)
		return


## Does a rock hide this place? By its own shape and depth as the camera sees it: it may also lie under the slope itself.
static func _covers(e: Array, place: Vector3) -> bool:
	var t: Transform3D = e[1]
	var k: Dictionary = kit()[(e[0] as String).trim_suffix(MIRROR)]
	var d := ScreenSieve.on_screen(place - t.origin)
	var p := Vector2(d.x / t.basis.x.length() * (-1.0 if (e[0] as String).ends_with(MIRROR) else 1.0), d.y / t.basis.y.length())
	var c := Vector2i(((p - (k.shape_from as Vector2)) / SHAPE).floor())
	var wide: int = k.shape_wide
	if c.x < 0 or c.y < 0 or c.x >= wide or c.y * wide + c.x >= (k.shape as PackedFloat32Array).size():
		return false
	return (place - t.origin).dot(ScreenSieve.TO_CAMERA) < float(k.shape[c.y * wide + c.x]) * t.basis.y.length() - 0.15


## The shape of a rock as the camera sees it when it faces it, in squares of SHAPE, without its outermost ones: how near to the camera each lies.
static func _draw_shape(k: Dictionary, a: Array) -> void:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var q := PackedVector2Array()
	q.resize(v.size())
	var box := Rect2(v[0].x, v[0].y * 0.8660254 - v[0].z * 0.5, 0.0, 0.0)
	for i in v.size():
		q[i] = Vector2(v[i].x, v[i].y * 0.8660254 - v[i].z * 0.5)
		box = box.expand(q[i])
	var wide := ceili(box.size.x / SHAPE) + 1
	var high := ceili(box.size.y / SHAPE) + 1
	var full := PackedFloat32Array()
	full.resize(wide * high)
	full.fill(-INF)
	for i in range(0, idx.size(), 3):
		var tri := PackedVector2Array([(q[idx[i]] - box.position) / SHAPE, (q[idx[i + 1]] - box.position) / SHAPE, (q[idx[i + 2]] - box.position) / SHAPE])
		var near := INF
		for n in 3:
			near = minf(near, v[idx[i + n]].y * 0.5 + v[idx[i + n]].z * 0.8660254)
		var low := tri[0].min(tri[1]).min(tri[2])
		var top := tri[0].max(tri[1]).max(tri[2])
		for y in range(floori(low.y), ceili(top.y) + 1):
			for x in range(floori(low.x), ceili(top.x) + 1):
				if x < wide and y < high and full[y * wide + x] < near and Geometry2D.point_is_inside_triangle(Vector2(x + 0.5, y + 0.5), tri[0], tri[1], tri[2]):
					full[y * wide + x] = near
	var own := full.duplicate()
	for y in high:
		for x in wide:
			if x == 0 or y == 0 or x == wide - 1 or y == high - 1 or minf(minf(full[y * wide + x - 1], full[y * wide + x + 1]), minf(full[(y - 1) * wide + x], full[(y + 1) * wide + x])) == -INF:
				own[y * wide + x] = -INF
	k["shape"] = own
	k["shape_wide"] = wide
	k["shape_from"] = box.position


## A rock where the bare slope would be seen. Every third site looks first, then the others look at those too: so it matters to nobody which is asked first.
func _fill(at: Vector2, site: Vector2i, rng: RandomNumberGenerator, list: Array) -> void:
	if not is_steep(Vector2i(at.floor())) or not _is_bare(at, site):
		return
	var turn := _face(at, rng)
	var place := Vector3(at.x, _ground(at), at.y)
	var big := rng.randf() < 0.6
	for k: Array in [["mk_outcrop_a", 0.95] if big else ["mk_boulder_b", 2.1], ["mk_outcrop_a", 0.7], ["mk_boulder_b", 1.6], ["mk_boulder_a", 1.2], ["mk_boulder_c", 1.1]]:
		if _stand(k[0], at + NEAR * 0.4, float(k[1]) * rng.randf_range(0.9, 1.15), turn, rng, list, true):
			if _covers(list[-1], place):
				return
			list.pop_back()


## Would the bare slope be seen at a place: does no rock stand before it in the picture? `site`: the one of the gaps' grid that asks.
func _is_bare(at: Vector2, site: Vector2i) -> bool:
	var seen := Vector3(at.x, _ground(at), at.y)
	var third := posmod(site.x + site.y, 3)
	for grid: int in 3 if third > 0 else 2:
		var i := _site_of(at, grid)
		var down: int = [4, 4, 4][grid]
		for y in range(i.y - 1, i.y + down):  # (towards the camera: a peak hides what lies 15 cells behind it)
			for x in range(i.x - 2, i.x + 3):
				if grid == GAPS and posmod(x + y, 3) >= third:
					continue
				for e: Array in _site(x, y, grid).get("list", []):
					if e[0] != SPRUCE and _covers(e, seen):
						return false
	return true


## How much of a place is desert, 0 to 1: at its border the rocks turn from grey to sandstone little by little.
func _sand(at: Vector2) -> float:
	var n := 0
	for d: Vector2i in [Vector2i.ZERO, Vector2i(5, 0), Vector2i(-5, 0), Vector2i(0, 5), Vector2i(0, -5), Vector2i(3, 3), Vector2i(-3, -3), Vector2i(3, -3)]:
		var c := Vector2i(at.floor()) + d
		n += int(world.generator.biome_at(c) == WorldGenerator.Biome.DESERT)
	return minf(n / 3.0, 1.0)


func _dry(at: Vector2) -> bool:
	return _sand(at) > 0.0


func _spruce(at: Vector2, rng: RandomNumberGenerator, list: Array) -> void:
	var size := rng.randf_range(cfg().grow.size[0], cfg().grow.size[1])
	if not is_rock(Vector2i(at.floor())):
		return
	var high := mesh_of(SPRUCE).get_aabb().end.y * size
	if rise(at) > 1.6 or allowed(at, high) < high * 0.9:
		return
	list.append([SPRUCE, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * size), Vector3(at.x, _ground(at) - 0.05, at.y)), _ground(at), rng.randf()])


## One rock at a place. It is made smaller where it would hide open ground behind the mountain, and moved back where it would stand on open
## ground before it. False: there is no room.
func _stand(id: String, at: Vector2, size: float, turn: float, rng: RandomNumberGenerator, list: Array, wedged := false) -> bool:  # wedged: it sits on the slope between others, not at its foot
	var k: Dictionary = kit()[id]
	var tall := size * rng.randf_range(0.88, 1.18)
	var flip := -1.0 if rng.randf() < 0.5 else 1.0
	for _try in 7:
		var basis := Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(size, tall, size))
		var before := false  # does a foot stand on open ground before the mountain, or beside it?
		var foot := INF
		for p: Vector3 in k.feet:
			var q := basis * Vector3(p.x * flip * 0.9, 0.0, p.z * 0.9)
			var there := at + Vector2(q.x, q.z)
			var c := Vector2i(there.floor())
			if not is_rock(c) and not (_in_niche(c) and _in_niche(c + Vector2i(0, 1))):
				before = true
				break
			if p.z > 0.0:
				foot = minf(foot, _ground(there))
		if before:
			at -= NEAR * 0.6
			size *= 0.95
			tall *= 0.95
			if not is_rock(Vector2i(at.floor())):
				return false
			continue
		foot = minf(foot, _ground(at)) if not wedged else lerpf(minf(foot, _ground(at)), _ground(at), 0.7)
		var land := _ground(at) - rise(at)
		var sunk := maxf(float(k.low[1]), 0.0) * tall + (0.3 if tall * float(k.high[1]) > 3.0 else 0.0) + (0.3 * tall * float(k.high[1]) if rise(at) > 0.4 and float(k.high[1]) < 3.0 and not wedged else 0.0)  # (a boulder on the slope lies in it)
		var pos := Vector3(at.x, foot - sunk, at.y)
		var fits := 1.0
		for h: Vector3 in k.hides:
			var q := pos + basis * Vector3(h.x * flip, h.y, h.z)
			var up := q.y - land
			if up <= 0.0:
				continue
			var may := allowed(Vector2(q.x, q.z), up)
			if up > may + 0.001:
				fits = minf(fits, maxf(may + land - pos.y, 0.0) / maxf(q.y - pos.y, 0.01))
		if fits >= 1.0:
			if flip < 0.0:
				id += MIRROR
			list.append([id, Transform3D(basis, pos), foot, rng.randf()])
			return true
		if fits < 0.35 or size < 0.45 and tall * float(k.high[1]) > 3.0:
			return false
		tall *= maxf(fits, 0.8) * 0.97
		size = maxf(size * lerpf(1.0, fits, 0.75), tall * 0.8)
		size = minf(size, tall * 1.35)
	return false


func load_chunk(chunk: Vector2i) -> bool:
	if not wanted():
		return true
	if _chunks.has(chunk) and _chunks[chunk] is Array:
		return true
	var n := world.chunk_size
	if not _chunks.has(chunk):
		_chunks[chunk] = {"row": 0, "list": [], "any": false}
		for y in range(-2, n + 2, 3):
			for x in range(-2, n + 2, 3):
				if is_rock(chunk * n + Vector2i(x, y)):
					_chunks[chunk].any = true
		return false
	var job: Dictionary = _chunks[chunk]
	if job.any and int(job.row) < 8:  # (an eighth at a time)
		_stand_all(chunk, int(job.row), 8, job.list)
		job.row += 1
		return false
	if job.any and int(job.row) == 8:
		_back(chunk)
		job.row += 1
		return false
	_chunks[chunk] = job.list
	_dirty = true
	return true


## All sites of both grids whose place lies in the chunk, a share of them at a time.
func _stand_all(chunk: Vector2i, share: int, of: int, list: Array) -> void:
	var n := world.chunk_size
	var box := Rect2(Vector2(chunk * n), Vector2(n, n))
	for grid: int in 3:
		var s := _step_of(grid)
		var c := box.get_center()
		var r := n * 0.70710678 + maxf(s.x, s.y)
		var rows := range(floori((c.dot(NEAR) - r) / s.y), ceili((c.dot(NEAR) + r) / s.y) + 1)
		for y: int in rows:
			if posmod(y, of) != share:
				continue
			for x in range(floori((c.dot(ACROSS) - r) / s.x) - 1, ceili((c.dot(ACROSS) + r) / s.x) + 1):
				var site := _site(x, y, grid)
				if not site.is_empty() and box.has_point(site.at):
					for e: Array in site.list:
						var box_ := (e[1] as Transform3D) * _box_of(e[0])
						list.append([e[0], e[1], e[2], e[3], ScreenSieve.frame(box_), box_.end.y - float(e[2]), roundf(_sand(site.at) * 8.0)])


func _box_of(id: String) -> AABB:
	return mesh_of(id).get_aabb()


## The rock behind and between the pieces: the climbing squares of the ground once more, broken up, in the stone of the mountain.
func _back(chunk: Vector2i) -> void:
	var n := world.chunk_size
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any := false
	var sand := -1.0
	var first := chunk * n * 2
	var o := Vector2(chunk * n)
	for y in n * 2:
		for x in n * 2:
			var p := first + Vector2i(x, y)
			var cell := Vector2i(p.x >> 1, p.y >> 1)
			if not is_rock(cell):
				continue
			var big := _from_edge(cell) > FULL
			if big and (x & 1 or y & 1):
				continue
			var w := 2 if big else 1
			var at4 := [p, p + Vector2i(w, 0), p + Vector2i(0, w), p + Vector2i(w, w)]
			var most := 0.0
			for q: Vector2i in at4:
				most = maxf(most, rise_at(q))
			if (most <= 0.0 or is_ledge(cell)) and _from_edge(cell) < float(cfg().apron) + 1.5:  # (further in it covers what lies level, too)
				continue
			any = true
			if y & 1 == 0 and x & 1 == 0 or sand < 0.0:
				sand = _sand(Vector2(cell))
			var v: Array[Vector3] = []
			for q: Vector2i in at4:
				var at := Vector2(q) * 0.5
				var here := Vector3(at.x, _ground(at), at.y)
				# moved along the camera's line only: it breaks up what the light sees, and never uncovers what lies behind
				var r := absf(_wander.get_noise_3dv(here * Vector3(9.0, 2.0, 9.0))) * 1.1 + _wander.get_noise_3dv(here * 14.0) * 0.25
				v.append(here - Vector3(o.x, 0.0, o.y) + ScreenSieve.TO_CAMERA * (0.04 + maxf(r, 0.0) * minf(rise_at(q), 1.0)))
			for tri: Array in ([[0, 1, 3], [0, 3, 2]] if (p.x + p.y) % 2 == 0 else [[0, 1, 2], [1, 3, 2]]):
				var a := v[tri[0]]
				var b := v[tri[1]]
				var c := v[tri[2]]
				st.set_normal((c - a).cross(b - a).normalized())
				for corner: Vector3 in [a, b, c]:
					st.set_uv(Vector2(sand, 0.0))
					st.add_vertex(corner)
	if not any:
		return
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = plain_stuff()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # (the pieces throw it)
	mi.position = Vector3(o.x - Iso3D.origin.x, 0.0, o.y - Iso3D.origin.y)
	add_child(mi)
	_backs[chunk] = mi


## The height of the ground as it will be drawn, without its dips.
func _ground(at: Vector2) -> float:
	var gen := world.generator
	return Iso3D.up_of_px(gen.land_level(at - Vector2(0.5, 0.5)) * Heights.level_px()) + rise(at)


func is_ready(chunk: Vector2i) -> bool:
	return not wanted() or _chunks.get(chunk) is Array


func free_chunk(chunk: Vector2i) -> void:
	if _chunks.erase(chunk):
		_dirty = true
		if _hollows != null:
			_hollows.forget(chunk)
	if _backs.has(chunk):
		_backs[chunk].queue_free()
		_backs.erase(chunk)
	if _rise.size() > 60000 or _sites.size() > 20000:  # (kept by nobody: it is reckoned anew)
		_rise.clear()
		_deep.clear()
		_run.clear()
		_rock.clear()
		_blocks.clear()
		_sites.clear()


func refresh(chunk: Vector2i, rect: Rect2i) -> void:
	if not wanted():
		return
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			if _rock.get(c, false) != (world.tile_cached(c) == TILE.ROCK) and _rock.has(c):
				_rock.clear()
				_run.clear()
				_rise.clear()
				_deep.clear()
				_blocks.clear()
				_sites.clear()
				free_chunk(chunk)
				while not load_chunk(chunk):
					pass
				return


# --- what is drawn ---------------------------------------------------------------------------------------------------

func shift(by: Vector3) -> void:
	if _spill != null:
		_spill.position += by  # (until tell() lays it anew)
	for mi: Node3D in _backs.values():
		mi.position += by
	_dirty = true


func step(delta: float) -> void:
	if not wanted() or view.rig == null or not view.rig.camera.is_inside_tree():
		return
	var cam := view.rig.camera
	if _hollows != null:
		_hollows.step(delta)
		if _hollows.moved:
			_dirty = true
			_hollows.moved = false
	if not _dirty and cam.position.distance_squared_to(_seen) < MOVE * MOVE:
		return
	_seen = cam.position
	_dirty = false
	var size := cam.get_viewport().get_visible_rect().size
	var half := Vector2(cam.size * 0.5 * size.x / maxf(size.y, 1.0), cam.size * 0.5) + Vector2.ONE * (MARGIN + MOVE)
	var o := Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	stuff()
	for m: ShaderMaterial in [_stuff, _dark, _plain]:
		m.set_shader_parameter("origin", Vector2(posmod(Iso3D.origin.x, Ground3D.PERIOD), posmod(Iso3D.origin.y, Ground3D.PERIOD)))
	var mid := ScreenSieve.on_screen(cam.position + o)
	var picture := Rect2(mid - half, half * 2.0)
	var fall := _fall()
	var lists := {}
	var dark := {}
	var cut := {}
	var dug := _hollows != null and not _hollows.all.is_empty()
	if _spill != null:
		_hollows.tell([_cut, _card], o, cam.position + o, _spill)
	for key: Variant in _chunks:
		if not _chunks[key] is Array:
			continue
		for e: Array in _chunks[key]:
			var frame: Rect2 = e[4]
			if picture.intersects(frame):
				var into := cut if dug and _hollows.cuts(e) else lists
				if not into.has(e[0]):
					into[e[0]] = []
				into[e[0]].append(e)
			if fall != Vector2.INF and float(e[5]) > LOW:
				var reach := float(e[5]) * 0.8  # (what is higher falls on rock anyway)
				if picture.intersects(frame.merge(Rect2(frame.position + fall * reach, frame.size))):
					if not dark.has(e[0]):
						dark[e[0]] = []
					dark[e[0]].append(e)
	if _hollows != null:
		_show(cut, _cuts, false, false, o, _cut)
	_show(lists, _many, false, cam.size > FAR_VIEW, o)
	_show(dark, _throws, true, true, o)


## How far a shadow falls on the ground, in the picture, for each unit of height (INF: nothing throws one now).
func _fall() -> Vector2:
	if not view.clock.live_sun:
		return Vector2.INF
	var way: Vector3 = view.clock.now.sun_dir
	return ScreenSieve.on_screen(Vector3(way.x, 0.0, way.z) / maxf(-way.y, 0.2)) - ScreenSieve.on_screen(Vector3.UP)


func _show(lists: Dictionary, into: Dictionary, shadow: bool, far: bool, o: Vector3, of: Material = null) -> void:
	for id: String in into:
		into[id].visible = lists.has(id)
	for id: String in lists:
		if not into.has(id):
			var mi := MultiMeshInstance3D.new()
			mi.name = id.replace(MIRROR, "_m") + ("_shadow" if shadow else "")
			mi.multimesh = MultiMesh.new()
			mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			mi.multimesh.use_custom_data = true
			mi.multimesh.mesh = mesh_of(id, far)
			mi.material_override = _needles if id == SPRUCE else (_dark if shadow else (of if of != null else stuff()))
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow else \
				GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if shadow:
				mi.layers = FrontLayer.BOTH
			add_child(mi)
			into[id] = mi
		var mm: MultiMesh = into[id].multimesh
		var mesh := mesh_of(id, far)
		if mm.mesh != mesh:
			mm.mesh = mesh
		var all: Array = lists[id]
		mm.instance_count = all.size()
		for i in all.size():
			var t: Transform3D = all[i][1]
			mm.set_instance_transform(i, Transform3D(t.basis, t.origin - o))
			mm.set_instance_custom_data(i, Color(all[i][2], all[i][3], maxf(all[i][5], 0.2), float(id.ends_with(MIRROR)) + 2.0 * float(all[i][6])))


## Pieces and triangles that are drawn now, their shadows too.
func count() -> Vector2i:
	var n := Vector2i.ZERO
	for d: Dictionary in [_many, _throws, _cuts]:
		for mi: MultiMeshInstance3D in d.values():
			if mi.visible:
				n += Vector2i(mi.multimesh.instance_count, mi.multimesh.instance_count * (mi.multimesh.mesh as ArrayMesh).surface_get_array_index_len(0) / 3)
	return n


func finish() -> void:
	_stuff = null
	_plain = null
	_dark = null
	_cut = null
	_card = null
	_needles = null
	_turned.clear()
