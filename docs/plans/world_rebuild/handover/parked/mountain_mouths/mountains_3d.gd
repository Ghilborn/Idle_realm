class_name Mountains3D
extends WorldLayer3D
## The mountains of the 3D view (docs/plans/world_rebuild, S5-07), a SAMPLE behind --mountains3d=1. The game's own mountain (Tile.ROCK, the
## depth and the height of scripts/world/mountains.gd) is cut into cliffs with ledges between them. The ledges are the ground itself:
## Ground3D adds rise() to its land, so grass, light and borders go on without a seam. Along the edge of each cliff stand sculpted
## pieces (tools/world3d/pieces/mountain.py) that go into each other; the mouths of caves and mines are pieces of the same rock.
## No rock covers ground where somebody can walk: it rises no faster from its far edge than the camera's own line (data, "behind").
## Numbers: data/world3d/mountains.json.

const FILE := "res://data/world3d/mountains.json"
const FAR_BACK := 34  # cells: so far behind a place its far edge is looked for
const BLOCK := 16
const FAR_IN := 34  # cells inside the rock from which it climbs no more
const MOVE := 1.5  # units the camera may go before it is chosen again what to draw
const MARGIN := 3.0
const NONE := Vector2(INF, INF)
const TILE := WorldGenerator.Tile
const MOUTH_WIDE := 3.0  # half the width of a mouth's piece: no other cliff stands there
const MOUTH_DEEP := 3.9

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
var _mouths := {}  # cell -> kind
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
			and world.generator.quarry_at(cell).is_empty()
	return _rock[cell]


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
	if back > 0 and not _in_mouth(Vector2(p) * 0.5) and _depth(p) > 1.2:  # (its first half cell lies level under the front of the cliff)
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
	return is_rock(cell) and rise_at(cell * 2 + Vector2i.ONE) > 0.5 and _climb(cell) < 0.95


func is_steep(cell: Vector2i) -> bool:
	return is_rock(cell) and _climb(cell) > 1.6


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


# --- the mouths ----------------------------------------------------------------------------------------------------

## Looks for mouths on and round a chunk, before anything asks how high the land is there.
func _look_for_mouths(chunk: Vector2i) -> void:
	var pois := world.generator.pois
	if pois == null or Dungeons.is_dungeon(chunk * world.chunk_size) or Upstairs.is_upstairs(chunk * world.chunk_size):
		return
	for d: Vector2i in [Vector2i(-6, -6), Vector2i(22, -6), Vector2i(-6, 22), Vector2i(22, 22)]:
		var p := pois.poi_in_region(pois.region_of(chunk * world.chunk_size + d))
		if not p.is_empty() and bool(p.get("anchored", false)):
			for prop: Dictionary in p.props:
				if cfg().mouth.has(prop.kind):
					_mouths[prop.cell] = prop.kind


## Is a place (cells) in the way into a cave or mine? There the ground stays as low as before it.
func _in_mouth(place: Vector2) -> bool:
	for c: Vector2i in _mouths:
		if absf(place.x - c.x - 0.5) < MOUTH_WIDE - 0.9 and place.y <= c.y + 0.1 and place.y > c.y - MOUTH_DEEP + 0.4:
			return true
	return false


## The mouth of a cave or a mine as a thing of the street (PieceLayer): its rock comes from here, what lies before it are the owner's models.
func mouth_things(kind: String) -> Array:
	return cfg().mouth[kind][1] if cfg().mouth.has(kind) else []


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
		_look_for_mouths(chunk)
		_chunks[chunk] = {"row": 0, "list": [], "any": false}
		for y in range(-2, n + 2, 3):
			for x in range(-2, n + 2, 3):
				if is_rock(chunk * n + Vector2i(x, y)):
					_chunks[chunk].any = true
		return false
	var job: Dictionary = _chunks[chunk]
	var apart: float = cfg().apart
	var from := Vector2(chunk * n)
	var first := Vector2i((from / apart).floor())
	var last := Vector2i(((from + Vector2.ONE * n) / apart).floor())
	var row := first.y + int(job.row)
	if job.any and row == last.y + 1:
		_back(chunk)
		job.row += 1
		return false
	if not job.any or row > last.y:
		_chunks[chunk] = job.list
		_dirty = true
		return true
	for x in range(first.x, last.x + 1):
		for tier: int in cfg().tiers.size():
			_stand(Vector2i(x, row), tier, chunk, job.list)
	job.row += 1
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
			if not is_rock(Vector2i(p.x >> 1, p.y >> 1)):
				continue
			var q: Array[Vector3] = []
			var lo := INF
			var hi := -INF
			for d: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				var h := rise_at(p + d)
				lo = minf(lo, h)
				hi = maxf(hi, h)
				var at := Vector2(p + d) * 0.5
				var push := Vector2(_wander.get_noise_2dv(at * 9.0), _wander.get_noise_2dv(at * 9.0 + Vector2(50, 0))) * 0.35
				q.append(Vector3(at.x - o.x + push.x, _ground(at) + 0.07, at.y - o.y + push.y))
			if hi - lo < 0.75:
				continue
			any = true
			for tri: Array in [[0, 1, 2], [0, 2, 3]]:
				var a := q[tri[0]]
				var b := q[tri[1]]
				var c := q[tri[2]]
				st.set_normal((c - a).cross(b - a).normalized())
				for v: Vector3 in [a, b, c]:
					st.set_uv(Vector2.ZERO)
					st.add_vertex(v)
	if not any:
		return
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = plain_stuff()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mi.position = Vector3(o.x - Iso3D.origin.x, 0.0, o.y - Iso3D.origin.y)
	add_child(mi)
	_backs[chunk] = mi


## One square of the net over a chunk: a piece of cliff if the edge of this tier goes through it.
func _stand(sq: Vector2i, tier: int, chunk: Vector2i, list: Array) -> void:
	var apart: float = cfg().apart
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([sq, tier])
	var middle := (Vector2(sq) + Vector2(0.5, 0.5)) * apart
	if absf(_inside(middle, tier)) > (1.3 if tier == 0 else 6.0):
		return
	var at := NONE
	var out := Vector2.ZERO
	for k in 5:
		var p := (Vector2(sq) + ([Vector2(0.5, 0.5), Vector2(0.2, 0.2), Vector2(0.8, 0.8), Vector2(0.2, 0.8), Vector2(0.8, 0.2)][k] as Vector2)) * apart
		for i in 5:
			out = _out(p, tier)
			var l := out.length()
			if l < 0.05:
				break
			p += out / l * clampf(_inside(p, tier) / l, -0.8, 0.8)
		if absf(_inside(p, tier)) < 0.12 and Vector2i((p / apart).floor()) == sq:
			at = p
			break
	if at == NONE or world.cell_to_chunk(Vector2i(at.floor())) != chunk:
		return
	out = _out(at, tier).normalized()
	if out.dot(Vector2(0.7071, 0.7071)) < -0.30:
		return  # (its face looks away from the camera)
	for c: Vector2i in _mouths:
		if tier == 0 and absf(at.x - c.x - 0.5) < MOUTH_WIDE and absf(at.y - c.y) < 2.4:
			return
	var foot := _ground(at + out * 0.75)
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
	var high := (tall + rng.randf_range(0.0, 0.55)) / float(piece[2])
	var wide := clampf(high * rng.randf_range(0.92, 1.12), 0.62, 1.35)
	var turn := atan2(out.x, out.y) + rng.randf_range(-0.22, 0.22)
	var pos := Vector3(at.x, foot - 0.05, at.y) - Vector3(out.x, 0.0, out.y) * rng.randf_range(0.0, 0.30)
	_put(list, piece[0], Transform3D(Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(wide, high, wide)), pos), foot, rng.randf())
	if rng.randf() < float(cfg().loose) * 0.5:  # what broke off lies before it
		for i in rng.randi_range(1, 3):
			var by := at + out * rng.randf_range(0.55, 1.5) + out.orthogonal() * rng.randf_range(-1.2, 1.2)
			var s := rng.randf_range(0.22, 0.95) * (1.0 if tier > 0 or is_rock(Vector2i(by.floor())) else 0.45)
			var roll := rng.randf()
			var b: Array = cfg().boulders[0]
			for q: Array in cfg().boulders:
				b = q
				roll -= float(q[1])
				if roll < 0.0:
					break
			if _in_mouth_way(by):
				continue
			var low := _ground(by)
			_put(list, b[0], Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * s), Vector3(by.x, low - 0.05 * s, by.y)), low, rng.randf())


func _in_mouth_way(at: Vector2) -> bool:
	for c: Vector2i in _mouths:
		if absf(at.x - c.x - 0.5) < 1.7 and at.y > c.y - 1.0 and at.y < c.y + 5.0:
			return true
	return false


## The height of the ground as it will be drawn, without its dips.
func _ground(at: Vector2) -> float:
	var gen := world.generator
	return Iso3D.up_of_px(gen.land_level(at - Vector2(0.5, 0.5)) * Heights.level_px()) + rise(at)


func _put(list: Array, id: String, t: Transform3D, foot: float, dice: float) -> void:
	var box := t * Pieces3D.mesh_of(id).get_aabb()
	list.append([id, t, foot, dice, ScreenSieve.frame(box)])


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


## A cave or mine opens on a cell: its rock. Told by PieceLayer when the thing comes.
func add_mouth(cell: Vector2i, kind: String) -> void:
	_mouths[cell] = kind
	var id: String = cfg().mouth[kind][0]
	var list: Array = []
	var foot := _ground(Vector2(cell) + Vector2(0.5, 0.6))
	_put(list, id, Transform3D(Basis.IDENTITY, Vector3(cell.x + 0.5, foot, cell.y)), foot, 0.5)
	_chunks[[cell]] = list
	_dirty = true


func drop_mouth(cell: Vector2i) -> void:
	_chunks.erase([cell])
	_dirty = true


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
			mi.material_override = stuff()
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			add_child(mi)
			_many[id] = mi
		var mm: MultiMesh = _many[id].multimesh
		var all: Array = lists[id]
		mm.instance_count = all.size()
		for i in all.size():
			var t: Transform3D = all[i][1]
			mm.set_instance_transform(i, Transform3D(t.basis, t.origin - o))
			mm.set_instance_custom_data(i, Color(all[i][2], all[i][3], 0.0, 0.0))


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
