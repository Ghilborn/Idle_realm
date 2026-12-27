class_name Mountains3D
extends WorldLayer3D
## The mountains of the 3D view (docs/plans/world_rebuild, S5-07), a SAMPLE behind --mountains3d=1. The game's own mountain (Tile.ROCK, the
## depth and the height of scripts/world/mountains.gd) becomes one mass of upright grey rock: crags with uneven pointed tops stand in
## staggered rows that climb with it, each row's feet behind the crests of the row before; spurs, low outcrops and boulders step down into
## the meadow, with pines among them. Under and between them the ground climbs as bare rock (rise() goes into Ground3D's land).
## Pieces: tools/world3d/pieces/mountain.py; the boulders are single stones of the owner's Rock Pile, and his whole piles lie at the foot.
## No rock covers ground where somebody can walk: a crest rises no higher than the camera's own line from the mountain's far edge (data,
## "behind"). Numbers: data/world3d/mountains.json.

const FILE := "res://data/world3d/mountains.json"
const KIT := "res://assets/world3d/pieces/mo_kit.json"
const FAR_BACK := 34  # cells: so far behind a place its far edge is looked for
const BLOCK := 16
const NICHE := Vector2i(3, 2)  # cells to each side of a mouth, and behind it, where the mountain stands back for the mouth's own rocks
const FULL := 5.0  # cells: further in, the rock between the pieces is drawn in squares of a cell, before that of half a cell
const FAR_IN := 34  # cells inside the rock from which it climbs no more
const MOVE := 1.0  # units the camera may go before it is chosen again what to draw
const MARGIN := 0.4
const FAR_VIEW := 32.0  # units high the picture is from which the far meshes do
const DOWN := 1.2247449  # so many units further back on the ground, along x and along z, the camera sees past a point one unit up
const ACROSS := Vector2(0.70710678, -0.70710678)
const NEAR := Vector2(0.70710678, 0.70710678)  # towards the camera on the ground
const MIRROR := "~"  # behind a piece's name: the same turned left to right
const TILE := WorldGenerator.Tile

static var on := -1
static var _cfg := {}
static var _kit := {}
static var _stuff: ShaderMaterial
static var _plain: ShaderMaterial
static var _turned := {}  # name -> the mirrored mesh

var _rock := {}  # cell -> bool
var _run := {}  # cell -> how many cells of rock lie behind it along the camera's line
var _deep := {}  # half cell -> how far inside the rock (cells), pushed about by ridges
var _blocks := {}  # square of BLOCK cells -> how far each lies from open ground
var _rise := {}  # half cell -> units
var _sites := {}  # [which grid, x, y] -> what stands there ({} = nothing)
var _stops := {}  # cell -> [plant, size]: the pines and bushes of the sites
var _chunks := {}  # chunk -> Array of [piece, Transform3D, foot, dice, screen frame, on the plain?]
var _many := {}  # piece -> MultiMeshInstance3D
var _throws := {}  # piece -> MultiMeshInstance3D: its shadow, thrown by the far mesh
var _backs := {}  # chunk -> MeshInstance3D: the rock between the pieces
var _wander := FastNoiseLite.new()
var _seen := Vector3.INF
var _dirty := false


static func wanted() -> bool:
	if on < 0:
		on = int("--mountains3d=1" in OS.get_cmdline_user_args())
	return on == 1


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


## Of each piece: how high, wide and deep it was made, and the points that reach furthest up in the picture.
static func kit() -> Dictionary:
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	return _kit


func setup(the_view: World3DView) -> void:
	super(the_view)
	ready_noise()


func ready_noise() -> void:
	_wander.seed = 4711
	_wander.frequency = 1.0 / float(cfg().wander[1])
	_wander.fractal_octaves = 3


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = Ground3D.make_material().duplicate()
		_stuff.shader = preload("res://shaders/world3d/mountain3d.gdshader")
		_stuff.set_shader_parameter("rock_a", load("res://assets/world3d/pieces/mo_rock_a.png"))
		_stuff.set_shader_parameter("rock_b", load("res://assets/world3d/pieces/mo_rock_b.png"))
		_stuff.set_shader_parameter("grain", load("res://assets/world3d/pieces/mo_grain.png"))
		_plain = _stuff.duplicate()
		_plain.set_shader_parameter("plain", true)
	return _stuff


static func plain_stuff() -> ShaderMaterial:
	stuff()
	return _plain


## The mesh of a piece, also of a mirrored one.
static func mesh_of(id: String, far := false) -> Mesh:
	var file := id.trim_suffix(MIRROR)
	if (far or file.begins_with("st_")) and ResourceLoader.exists(Pieces3D.FILES % (file + "_lo")):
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


## What grows on a cell of the mountain ([] = nothing): the pieces of the woods, by the sites round it.
func plant_at(cell: Vector2i) -> Array:
	if not is_rock(cell):
		return []
	for y in range(-1, 2):
		for x in range(-1, 2):
			for foot: bool in [true, false]:
				var i := _site_of(Vector2(cell) + Vector2(x, y) * 1.4 + Vector2(0.5, 0.5), foot)
				_site(i.x, i.y, foot)
	return _stops.get(cell, [])


# --- what stands where ---------------------------------------------------------------------------------------------
# Two grids that lie as the picture does (across it, and away from the camera): the crags, and closer the small things of the foot.

func _step_of(foot: bool) -> Vector2:
	var s: Array = cfg().foot.apart if foot else cfg().crags.apart
	return Vector2(s[0], s[1])


func _site_of(at: Vector2, foot: bool) -> Vector2i:
	var s := _step_of(foot)
	var y := roundi(at.dot(NEAR) / s.y)
	return Vector2i(roundi(at.dot(ACROSS) / s.x - (0.5 if y & 1 else 0.0)), y)


## What stands at a site: {at, list: [[piece, transform, foot, dice, on the plain?]]}, or {}.
func _site(x: int, y: int, foot: bool) -> Dictionary:
	var key := Vector3i(x, y, int(foot))
	if _sites.has(key):
		return _sites[key]
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([x, y, foot, world.generator.world_seed])
	var s := _step_of(foot)
	var at := ACROSS * (x + (0.5 if y & 1 else 0.0) + rng.randf_range(-0.30, 0.30)) * s.x + NEAR * (y + rng.randf_range(-0.28, 0.28)) * s.y
	var out := {}
	if is_rock(Vector2i(at.floor())):
		var deep := _deep_at(at)
		out = {"at": at, "list": []}
		if foot:
			_at_foot(at, deep, rng, out.list)
		else:
			_crag(at, deep, rng, out.list)
	elif foot and rng.randf() < float(cfg().strewn[0]) and is_rock(Vector2i((at - NEAR * float(cfg().strewn[1])).floor())) and world.generator.tile_at(Vector2i(at.floor())) in [TILE.GRASS, TILE.TALL_GRASS]:
		out = {"at": at, "list": []}  # (a small stone that rolled out into the grass: nobody is stopped by it)
		var id: String = ["mo_stone_a", "mo_stone_b", "mo_stone_c"][rng.randi() % 3]
		var up := rng.randf_range(0.18, 0.42) / float(kit()[id].high)
		out.list.append([id, Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3(up, up, up) * Vector3(1.0, 1.15, 1.0)), Vector3(at.x, _ground(at) - 0.06, at.y)), _ground(at), rng.randf(), true])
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
	return PI * 0.25 + clampf(off * 0.45, -0.62, 0.62) + rng.randf_range(-0.24, 0.24)


func _crag(at: Vector2, deep: float, rng: RandomNumberGenerator, list: Array) -> void:
	var c: Dictionary = cfg().crags
	if deep < float(c.from):
		return
	var slow := clampf(0.5 + _wander.get_noise_2dv(at * 0.55 + Vector2(300, 0)) * 1.3, 0.0, 1.0)
	var tall := lerpf(c.high[0], c.high[1], slow) * rng.randf_range(0.80, 1.18)
	tall *= lerpf(float(c.first), 1.0, smoothstep(float(c.from), float(c.from) + 4.5, deep))
	var turn := _face(at, rng)
	var ids: Array = c.pieces if tall > float(c.spur_to) else c.spurs
	var id: String = ids[rng.randi() % ids.size()]
	if _stand(id, at, tall, float(c.sunk), turn, rng, list) and rng.randf() < float(cfg().grow.high):
		var by := at + Vector2(sin(turn), cos(turn)) * rng.randf_range(1.9, 2.6) + ACROSS * rng.randf_range(-1.2, 1.2)
		if is_rock(Vector2i(by.floor())):
			_stops[Vector2i(by.floor())] = ["tr_pine_b", rng.randf_range(0.42, 0.62)]
	if list.is_empty():  # (no room for so much: something low, so that the slope is nowhere bare)
		_stand("mo_spur_b", at, minf(tall, 3.0), 0.5, turn, rng, list)
	if list.is_empty():
		_stand("mo_crop_a", at, 1.6, 0.3, turn, rng, list)


func _at_foot(at: Vector2, deep: float, rng: RandomNumberGenerator, list: Array) -> void:
	var f: Dictionary = cfg().foot
	var cell := Vector2i(at.floor())
	if deep < 3.2 and (_in_niche(cell + Vector2i(1, 1)) or _in_niche(cell + Vector2i(2, 2)) or _in_niche(cell + Vector2i(2, 0)) or _in_niche(cell - Vector2i(2, 0))):
		_stand("mo_crop_a" if rng.randf() < 0.45 else "mo_spur_b", at, rng.randf_range(2.0, 3.2), 0.3, _face(at, rng), rng, list)  # (the mountain closes round the rocks of a mouth)
		return
	if deep > float(f.to):
		return
	var pick := rng.randf()
	for k: Array in f.pieces:
		pick -= float(k[1])
		if pick >= 0.0:
			continue
		if (k[0] as String).begins_with("tr_"):
			_stops[Vector2i(at.floor())] = [k[0], rng.randf_range(k[2], k[3])]
		elif (k[0] as String).begins_with("st_"):
			list.append([k[0], Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * rng.randf_range(k[2], k[3])), Vector3(at.x, _ground(at), at.y)), 0.0, rng.randf(), true])
		else:
			_stand(k[0], at, rng.randf_range(k[2], k[3]) * lerpf(0.75, 1.25, clampf(deep / float(f.to), 0.0, 1.0)), 0.12, PI * 0.25 + rng.randf_range(-0.75, 0.75) if k[0].contains("crop") else rng.randf() * TAU, rng, list)
		return


## One piece at a place, `tall` units over the ground there and `sunk` in it. It is made smaller where it would hide open ground behind the
## mountain, and moved back where it would stand on open ground before it. False: there is no room.
func _stand(id: String, at: Vector2, tall: float, sunk: float, turn: float, rng: RandomNumberGenerator, list: Array) -> bool:
	var k: Dictionary = kit()[id]
	var high := float(k.high)
	var up := (tall + sunk) / high
	var wide := clampf(up * rng.randf_range(0.90, 1.12), 0.74, 1.22) if high > 3.0 else up * rng.randf_range(0.90, 1.15)
	wide = clampf(wide, up * 0.72, up * 1.55)
	for _try in 5:
		var basis := Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(wide, up, wide))
		var open := false
		for p: Vector2 in [Vector2(0.0, 0.42), Vector2(-0.40, 0.18), Vector2(0.40, 0.18)]:
			var q := basis * Vector3(p.x * float(k.wide), 0.0, p.y * float(k.deep))
			var c := Vector2i((at + Vector2(q.x, q.z)).floor())
			open = open or not (is_rock(c) or _in_niche(c) and _in_niche(c + Vector2i(0, 1)))
		if open:
			at -= NEAR * 0.55
			if not is_rock(Vector2i(at.floor())):
				return false
			continue
		var ahead := basis * Vector3(0.0, 0.0, 0.40 * float(k.deep))
		var foot := minf(_ground(at), _ground(at + Vector2(ahead.x, ahead.z)))
		var land := foot - minf(rise(at), rise(at + Vector2(ahead.x, ahead.z)))
		var pos := Vector3(at.x, foot - sunk, at.y)
		var fits := 1.0
		for h: Array in k.hides:
			var q := pos + basis * Vector3(h[0], h[1], h[2])
			var may := allowed(Vector2(q.x, q.z), q.y - land) + land
			if q.y > may + 0.001:
				fits = minf(fits, (may - pos.y) / maxf(q.y - pos.y, 0.01))
		if fits >= 1.0:
			if rng.randf() < 0.5 and not k.has("still"):
				id += MIRROR
			list.append([id, Transform3D(basis, pos), foot, rng.randf(), foot - land < 0.3])
			return true
		if fits < 0.2 or up * fits * high < 0.7:
			return false
		up *= fits * 0.97
		wide = minf(wide, maxf(up * 1.5, wide * (0.5 + 0.5 * fits)))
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
	for foot: bool in [false, true]:
		var s := _step_of(foot)
		var c := box.get_center()
		var r := n * 0.70710678 + maxf(s.x, s.y)
		var rows := range(floori((c.dot(NEAR) - r) / s.y), ceili((c.dot(NEAR) + r) / s.y) + 1)
		for y: int in rows:
			if posmod(y, of) != share:
				continue
			for x in range(floori((c.dot(ACROSS) - r) / s.x) - 1, ceili((c.dot(ACROSS) + r) / s.x) + 1):
				var site := _site(x, y, foot)
				if not site.is_empty() and box.has_point(site.at):
					for e: Array in site.list:
						list.append([e[0], e[1], e[2], e[3], ScreenSieve.frame((e[1] as Transform3D) * _box_of(e[0])), e[4]])


func _box_of(id: String) -> AABB:
	return mesh_of(id).get_aabb()


## The rock behind and between the pieces: the climbing squares of the ground once more, broken up, in the stone of the mountain.
func _back(chunk: Vector2i) -> void:
	var n := world.chunk_size
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any := false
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
			if most <= 0.0:
				continue
			any = true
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
					st.set_uv(Vector2.ZERO)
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
		_stops.clear()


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
				_stops.clear()
				free_chunk(chunk)
				while not load_chunk(chunk):
					pass
				return


# --- what is drawn ---------------------------------------------------------------------------------------------------

func shift(by: Vector3) -> void:
	for mi: Node3D in _backs.values():
		mi.position += by
	_dirty = true


func step(_delta: float) -> void:
	if not wanted() or view.rig == null or not view.rig.camera.is_inside_tree():
		return
	var cam := view.rig.camera
	if not _dirty and cam.position.distance_squared_to(_seen) < MOVE * MOVE:
		return
	_seen = cam.position
	_dirty = false
	var size := cam.get_viewport().get_visible_rect().size
	var half := Vector2(cam.size * 0.5 * size.x / maxf(size.y, 1.0), cam.size * 0.5) + Vector2.ONE * (MARGIN + MOVE)
	var o := Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	for m: ShaderMaterial in [stuff(), plain_stuff()]:
		m.set_shader_parameter("origin", Vector2(posmod(Iso3D.origin.x, Ground3D.PERIOD), posmod(Iso3D.origin.y, Ground3D.PERIOD)))
	var mid := ScreenSieve.on_screen(cam.position + o)
	var picture := Rect2(mid - half, half * 2.0)
	var fall := _fall()
	var lists := {}
	var dark := {}
	for key: Variant in _chunks:
		if not _chunks[key] is Array:
			continue
		for e: Array in _chunks[key]:
			var frame: Rect2 = e[4]
			if picture.intersects(frame):
				if not lists.has(e[0]):
					lists[e[0]] = []
				lists[e[0]].append(e)
			if fall != Vector2.INF and (e[0] as String).begins_with("mo_") and not (cam.size > FAR_VIEW and (e[0] as String).begins_with("mo_stone")):
				var reach := float((e[1] as Transform3D).basis.y.y) * float(kit()[(e[0] as String).trim_suffix(MIRROR)].high) * 0.8  # (what is higher falls on rock anyway)
				if picture.intersects(frame.merge(Rect2(frame.position + fall * reach, frame.size))):
					if not dark.has(e[0]):
						dark[e[0]] = []
					dark[e[0]].append(e)
	_show(lists, _many, false, cam.size > FAR_VIEW, o)
	_show(dark, _throws, true, true, o)


## How far a shadow falls on the ground, in the picture, for each unit of height (INF: nothing throws one now).
func _fall() -> Vector2:
	if not view.clock.live_sun:
		return Vector2.INF
	var way: Vector3 = view.clock.now.sun_dir
	return ScreenSieve.on_screen(Vector3(way.x, 0.0, way.z) / maxf(-way.y, 0.2)) - ScreenSieve.on_screen(Vector3.UP)


func _show(lists: Dictionary, into: Dictionary, shadow: bool, far: bool, o: Vector3) -> void:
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
			mi.material_override = stuff() if id.begins_with("mo_") else PieceLayer.skin("models_out")
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow else \
				(GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if id.begins_with("mo_") else GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
			if shadow:
				mi.layers = FrontLayer.both()
			add_child(mi)
			into[id] = mi
		var mm: MultiMesh = into[id].multimesh
		if id.begins_with("mo_"):
			var mesh := mesh_of(id, far)
			if mm.mesh != mesh:
				mm.mesh = mesh
		var all: Array = lists[id]
		mm.instance_count = all.size()
		for i in all.size():
			var t: Transform3D = all[i][1]
			mm.set_instance_transform(i, Transform3D(t.basis, t.origin - o))
			mm.set_instance_custom_data(i, Color(all[i][2], all[i][3], 1.0 if all[i][5] else 0.0, 1.0 if id.ends_with(MIRROR) else 0.0))


## Pieces and triangles that are drawn now, their shadows too.
func count() -> Vector2i:
	var n := Vector2i.ZERO
	for d: Dictionary in [_many, _throws]:
		for mi: MultiMeshInstance3D in d.values():
			if mi.visible:
				n += Vector2i(mi.multimesh.instance_count, mi.multimesh.instance_count * (mi.multimesh.mesh as ArrayMesh).surface_get_array_index_len(0) / 3)
	return n


func finish() -> void:
	_stuff = null
	_plain = null
	_turned.clear()
