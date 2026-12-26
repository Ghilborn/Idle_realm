class_name Mountains3D
extends WorldLayer3D
## The mountains of the 3D view (docs/plans/world_rebuild, S5-07), a SAMPLE behind --mountains3d=1. The game's own mountain (Tile.ROCK, the
## depth and the height of scripts/world/mountains.gd) is cut into cliffs with ledges between them. The ledges are the ground itself:
## Ground3D adds rise() to its land, so grass, light and borders go on without a seam. Along the edge of each cliff stand sculpted
## pieces (tools/world3d/pieces/mountain.py) that go into each other, and before its foot lie the owner's rock piles.
## No rock covers ground where somebody can walk: it rises no faster from its far edge than the camera's own line (data, "behind").
## Numbers: data/world3d/mountains.json.

const FILE := "res://data/world3d/mountains.json"
const FAR_BACK := 34  # cells: so far behind a place its far edge is looked for
const BLOCK := 16
const NICHE := Vector2i(3, 2)  # cells to each side of a mouth, and behind it, where the mountain stands back for the mouth's own rocks
const FILL := 90  # the `tier` of a piece that only fills a gap
const FILL_APART := 1.3
const SUNK := 0.28  # units: so deep a piece stands in the ground
const PARTS := 2  # into so many parts each way a steep square of the ground is broken
const FAR_IN := 34  # cells inside the rock from which it climbs no more
const MOVE := 1.5  # units the camera may go before it is chosen again what to draw
const MARGIN := 3.0
const TILE := WorldGenerator.Tile

static var on := -1
static var _cfg := {}
static var _stuff: ShaderMaterial
static var _plain: ShaderMaterial

var _rock := {}  # cell -> bool
var _run := {}  # cell -> how many cells of rock lie behind it along the camera's line
var _deep := {}  # half cell -> how far inside the rock (cells), pushed about by ridges
var _blocks := {}  # square of BLOCK cells -> how far each lies from open ground
var _rise := {}  # half cell -> units
var _chunks := {}  # chunk -> Array of [piece, Transform3D, foot, dice, screen frame]
var _many := {}  # piece -> MultiMeshInstance3D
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


func setup(the_view: World3DView) -> void:
	super(the_view)
	_wander.seed = 4711
	_wander.frequency = 1.0 / float(cfg().wander[1])
	_wander.fractal_octaves = 3


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = Ground3D.make_material().duplicate()
		_stuff.shader = preload("res://shaders/world3d/mountain3d.gdshader")
		_stuff.set_shader_parameter("rock_a", load("res://assets/world3d/pieces/mo_rock_a.png"))
		_stuff.set_shader_parameter("rock_b", load("res://assets/world3d/pieces/mo_rock_b.png"))
		_plain = _stuff.duplicate()
		_plain.set_shader_parameter("plain", true)
	return _stuff


static func plain_stuff() -> ShaderMaterial:
	stuff()
	return _plain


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


## Units that the ledge at a place in the rock lies over the plain. `p`: half cells, as Ground3D has them (cell (x, y) reaches from 2x to 2x + 2).
func rise_at(p: Vector2i) -> float:
	if _rise.has(p):
		return _rise[p]
	var h := 0.0
	var back := 1 << 20
	for c: Vector2i in [Vector2i((p.x - 1) >> 1, (p.y - 1) >> 1), Vector2i(p.x >> 1, (p.y - 1) >> 1), Vector2i((p.x - 1) >> 1, p.y >> 1), Vector2i(p.x >> 1, p.y >> 1)]:
		if not is_rock(c):
			back = 0
			break
		back = mini(back, int(_run.get(c, -1)) if _run.has(c) else _behind(c))
	if back > 0 and _depth(p) > 1.45:  # (its first half cell lies level under the front of the cliff)
		var d := _depth(p) if back > 0 else 0.0
		var from := 0.0
		for t: Array in cfg().tiers:
			if d < float(t[0]) and float(t[0]) > 0.0:
				break
			h = float(t[1])
			from = float(t[0])
		h += maxf(d - from, 0.0) * float(cfg().slope) + _wander.get_noise_2dv(Vector2(p) * 1.4 + Vector2(90, 0)) * 0.55
		h = minf(h, back * float(cfg().behind))
	_rise[p] = h
	return h


## The same between the half cells.
func rise(place: Vector2) -> float:
	var q := place * 2.0
	var i := Vector2i(q.floor())
	var f := q - q.floor()
	return lerpf(lerpf(rise_at(i), rise_at(i + Vector2i(1, 0)), f.x), lerpf(rise_at(i + Vector2i(0, 1)), rise_at(i + Vector2i.ONE), f.x), f.y)


## How much the ground of a cell climbs, in units.
func _climb(cell: Vector2i) -> float:
	var lo := INF
	var hi := -INF
	for y in 3:
		for x in 3:
			var h := rise_at(cell * 2 + Vector2i(x, y))
			lo = minf(lo, h)
			hi = maxf(hi, h)
	return hi - lo


## Is a cell of rock a ledge where grass grows?
func is_ledge(cell: Vector2i) -> bool:
	return is_rock(cell) and rise_at(cell * 2 + Vector2i.ONE) > 0.5 and _climb(cell) < 0.7


## Is it the wall of a cliff?
func is_steep(cell: Vector2i) -> bool:
	return is_rock(cell) and _climb(cell) >= 0.7


## What grows on a ledge ("" = nothing): the pieces of the woods.
func plant_at(cell: Vector2i) -> Array:
	if not is_ledge(cell):
		return []
	var dice := world.generator.cell_random(cell, 311)
	for id: String in cfg().grow:
		dice -= float(cfg().grow[id])
		if dice < 0.0:
			return [id, lerpf(0.55, 0.85, world.generator.cell_random(cell, 312))]
	return []


# --- the cliffs ----------------------------------------------------------------------------------------------------

## Below 0 outside the edge of a cliff, above it inside, in cells. `tier` 0 is the foot of the mountain.
func _inside(at: Vector2, tier: int) -> float:
	if tier > 0:
		var q := at * 2.0
		var i := Vector2i(q.floor())
		var f := q - q.floor()
		return lerpf(lerpf(_depth(i), _depth(i + Vector2i(1, 0)), f.x), lerpf(_depth(i + Vector2i(0, 1)), _depth(i + Vector2i.ONE), f.x), f.y) - float(cfg().tiers[tier][0])
	var c := Vector2i(at.floor())
	var f := at - at.floor() - Vector2(0.5, 0.5)
	var wx := [0.5 * (0.5 - f.x) * (0.5 - f.x), 0.75 - f.x * f.x, 0.5 * (0.5 + f.x) * (0.5 + f.x)]
	var wy := [0.5 * (0.5 - f.y) * (0.5 - f.y), 0.75 - f.y * f.y, 0.5 * (0.5 + f.y) * (0.5 + f.y)]
	var s := 0.0
	for y in 3:
		for x in 3:
			if is_rock(c + Vector2i(x - 1, y - 1)):
				s += float(wx[x]) * float(wy[y])
	return (s - 0.55) * 1.4


func _out(at: Vector2, tier: int) -> Vector2:
	const D := 0.45
	return -Vector2(_inside(at + Vector2(D, 0), tier) - _inside(at - Vector2(D, 0), tier), _inside(at + Vector2(0, D), tier) - _inside(at - Vector2(0, D), tier)) / (2.0 * D)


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
	if job.any and int(job.row) < n:
		for x in n:
			var cell := chunk * n + Vector2i(x, int(job.row))
			if is_rock(cell):
				for tier: int in cfg().tiers.size():
					_stand(cell, tier, chunk, job.list)
		job.row += 1
		return false
	if job.any and int(job.row) == n:
		for y in n:
			for x in n:
				_fill(chunk * n + Vector2i(x, y), chunk, job.list)
		job.row += 1
		return false
	if job.any and int(job.row) == n + 1:
		_back(chunk)
		job.row += 1
		return false
	_chunks[chunk] = job.list
	_dirty = true
	return true


## Where a wall is left bare (two cliffs run into each other, or it bends) one more piece goes before it.
func _fill(cell: Vector2i, chunk: Vector2i, list: Array) -> void:
	if not is_steep(cell):
		return
	var at := Vector2(cell) + Vector2(0.5, 0.5)
	if _taken(at, -2, chunk, list):
		return
	var out := -Vector2(rise(at + Vector2(0.8, 0)) - rise(at - Vector2(0.8, 0)), rise(at + Vector2(0, 0.8)) - rise(at - Vector2(0, 0.8)))
	if out.length() < 0.5:
		return
	out = out.normalized()
	if out.dot(Vector2(0.7071, 0.7071)) < 0.05:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([cell, "fill"])
	_piece(at + out * 0.35, out, FILL, rng, list, at)


## Is there a piece of this cliff near already, in this chunk or one beside it?
func _taken(at: Vector2, tier: int, chunk: Vector2i, list: Array) -> bool:
	var near := pow(float(cfg().apart) if tier > -2 else FILL_APART, 2.0)
	for y in range(-1, 2):
		for x in range(-1, 2):
			var there: Variant = _chunks.get(chunk + Vector2i(x, y))
			if there is Dictionary:
				there = there.list if x != 0 or y != 0 else list
			if there is Array:
				for e: Array in there:
					if (e[5] == tier or tier == -2 and e[5] >= 0) and (e[6] as Vector2).distance_squared_to(at) < near:
						return true
	return false


## The rock behind and between the pieces: the steep squares of the ground once more, broken up, in the stone of the mountain.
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
			if not is_steep(Vector2i(p.x >> 1, p.y >> 1)):
				continue
			var flat := [rise_at(p), rise_at(p + Vector2i(1, 0)), rise_at(p + Vector2i.ONE), rise_at(p + Vector2i(0, 1))]
			if float(flat.max()) - float(flat.min()) < 0.4:
				continue  # (the ground itself lies there)
			any = true
			var q: Array[Vector3] = []
			for v in PARTS + 1:
				for u in PARTS + 1:
					var at := (Vector2(p) + Vector2(u, v) / PARTS) * 0.5
					var here := Vector3(at.x, _ground(at), at.y)
					# moved along the camera's line only: it breaks up what the light sees, and never uncovers what lies behind
					var r := _wander.get_noise_3dv(here * Vector3(3.0, 8.0, 3.0)) * 0.30 + _wander.get_noise_3dv(here * 9.0) * 0.12
					q.append(here - Vector3(o.x, 0.0, o.y) + ScreenSieve.TO_CAMERA * (0.22 + r))
			for v in PARTS:
				for u in PARTS:
					var i := v * (PARTS + 1) + u
					for tri: Array in ([[i, i + 1, i + PARTS + 2], [i, i + PARTS + 2, i + PARTS + 1]] if (u + v) % 2 == 0 else [[i, i + 1, i + PARTS + 1], [i + 1, i + PARTS + 2, i + PARTS + 1]]):
						var a := q[tri[0]]
						var b := q[tri[1]]
						var c := q[tri[2]]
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


## A piece of cliff where the edge of this tier goes through or by a cell, if none stands near.
func _stand(cell: Vector2i, tier: int, chunk: Vector2i, list: Array) -> void:
	var at := Vector2(cell) + Vector2(0.5, 0.5)
	if absf(_inside(at, tier)) > (0.7 if tier == 0 else 1.6):
		return
	var out := Vector2.ZERO
	for i in 6:
		out = _out(at, tier)
		var l := out.length()
		if l < 0.05:
			return
		at += out / l * clampf(_inside(at, tier) / l, -0.6, 0.6)
	if absf(_inside(at, tier)) > 0.3 or at.distance_squared_to(Vector2(cell) + Vector2(0.5, 0.5)) > 4.0 or _taken(at, tier, chunk, list):
		return
	out = _out(at, tier).normalized()
	if out.dot(Vector2(0.7071, 0.7071)) < 0.0:
		return  # (its face looks away from the camera)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([cell, tier])
	_piece(at, out, tier, rng, list, at)


## One piece of cliff at a place, its face towards `out`, as high as the wall there; and what broke off before it.
func _piece(at: Vector2, out: Vector2, tier: int, rng: RandomNumberGenerator, list: Array, edge: Vector2) -> void:
	var foot := minf(_ground(at + out * 0.75), minf(_ground(at + out * 1.35), _ground(at + Vector2(0.95, 0.95))))  # (down to the ledge before it, also as the camera sees it)
	var top := maxf(_ground(at - out * 1.0), _ground(at - out * 1.6))
	var tall := top - foot
	if tall < 1.1:
		return
	var pick := rng.randf()
	var piece: Array = cfg().pieces[0]
	for q: Array in cfg().pieces:
		piece = q
		pick -= float(q[1])
		if pick < 0.0:
			break
	var big := 1.0 if rng.randf() > 0.16 else 1.35  # (here and there one great block)
	var high := (tall + SUNK + rng.randf_range(0.30, 0.85)) * lerpf(1.0, big, 0.45) / float(piece[2])
	var wide := maxf(clampf(high * rng.randf_range(0.92, 1.12), 0.62, 1.30) * big, high / 1.5)
	var turn := atan2(out.x, out.y) + rng.randf_range(-0.30, 0.30)
	var pos := Vector3(at.x, foot - SUNK, at.y) + Vector3(out.x, 0.0, out.y) * (rng.randf_range(0.05, 0.35) if tier == 0 else rng.randf_range(0.35, 0.75))
	_put(list, piece[0], Transform3D(Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(wide, high, wide)), pos), foot, rng.randf(), tier, edge)
	if tier == 0 and rng.randf() < float(cfg().piles):
		var by := at + out * rng.randf_range(0.75, 1.25) + out.orthogonal() * rng.randf_range(-0.8, 0.8)
		if world.generator.tile_at(Vector2i(by.floor())) != TILE.ROAD:
			_put(list, ["st_rock_pile_a", "st_rock_pile_b"][rng.randi() % 2], Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * rng.randf_range(0.75, 1.15)), Vector3(by.x, _ground(by), by.y)), 0.0, 0.0)
	if tier != 0 and rng.randf() < float(cfg().loose) * 0.5:  # what broke off lies before it (at the foot the owner's rock piles do)
		for i in rng.randi_range(2, 4):
			var by := at + out * rng.randf_range(0.55, 1.5) + out.orthogonal() * rng.randf_range(-1.2, 1.2)
			var s := lerpf(0.16, 0.95, pow(rng.randf(), 1.7)) * (1.0 if tier > 0 or is_rock(Vector2i(by.floor())) else 0.45)
			var roll := rng.randf()
			var b: Array = cfg().boulders[0]
			for q: Array in cfg().boulders:
				b = q
				roll -= float(q[1])
				if roll < 0.0:
					break
			var low := _ground(by)
			_put(list, b[0], Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * s), Vector3(by.x, low - 0.05 * s, by.y)), low, rng.randf())


## The height of the ground as it will be drawn, without its dips.
func _ground(at: Vector2) -> float:
	var gen := world.generator
	return Iso3D.up_of_px(gen.land_level(at - Vector2(0.5, 0.5)) * Heights.level_px()) + rise(at)


func _put(list: Array, id: String, t: Transform3D, foot: float, dice: float, tier := -1, edge := Vector2.INF) -> void:
	var box := t * Pieces3D.mesh_of(id).get_aabb()
	list.append([id, t, foot, dice, ScreenSieve.frame(box), tier, edge])


func is_ready(chunk: Vector2i) -> bool:
	return not wanted() or _chunks.get(chunk) is Array


func free_chunk(chunk: Vector2i) -> void:
	if _chunks.erase(chunk):
		_dirty = true
	if _backs.has(chunk):
		_backs[chunk].queue_free()
		_backs.erase(chunk)
	if _rise.size() > 60000:  # (kept by nobody: it is reckoned anew)
		_rise.clear()
		_deep.clear()
		_run.clear()
		_rock.clear()
		_blocks.clear()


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
	var lists := {}
	for key: Variant in _chunks:
		if not _chunks[key] is Array:
			continue
		for e: Array in _chunks[key]:
			if picture.intersects(e[4]):
				if not lists.has(e[0]):
					lists[e[0]] = []
				lists[e[0]].append(e)
	for id: String in _many:
		_many[id].visible = lists.has(id)
	for id: String in lists:
		if not _many.has(id):
			var mi := MultiMeshInstance3D.new()
			mi.name = id
			mi.multimesh = MultiMesh.new()
			mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			mi.multimesh.use_custom_data = true
			mi.multimesh.mesh = Pieces3D.mesh_of(id)
			mi.material_override = stuff() if id.begins_with("mo_") else PieceLayer.skin("models_out")
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			add_child(mi)
			_many[id] = mi
		var mm: MultiMesh = _many[id].multimesh
		var all: Array = lists[id]
		mm.instance_count = all.size()
		for i in all.size():
			var t: Transform3D = all[i][1]
			mm.set_instance_transform(i, Transform3D(t.basis, t.origin - o))
			mm.set_instance_custom_data(i, Color(all[i][2], all[i][3], 1.0 if all[i][5] == 0 else 0.0, 0.0))


## Pieces and triangles that are drawn now.
func count() -> Vector2i:
	var n := Vector2i.ZERO
	for mi: MultiMeshInstance3D in _many.values():
		if mi.visible:
			n += Vector2i(mi.multimesh.instance_count, mi.multimesh.instance_count * (mi.multimesh.mesh as ArrayMesh).surface_get_array_index_len(0) / 3)
	return n


func finish() -> void:
	_stuff = null
	_plain = null
