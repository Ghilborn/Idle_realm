class_name Grass3D
extends Node3D
## The grass that stands on the ground's tile (stages/stage_2.md S2-38, stage_4.md S4-04): short blades on lawns, ankle to shin high ones in the
## open meadow, waist high patches on Tile.TALL_GRASS, where and how the 2D game has them (TerrainArt.grass_tile, _tall_tile).
## Ground3D owns it and tells it which chunks are there. Per 8 x 8 cells one MultiMesh, its tufts in an order that lets the quality steps
## leave out any share of them. Wind, the hero's legs, borders and colours are made by shaders/world3d/grass.gdshader.

const PART := 8  # cells along one side of a mesh
const CHUNK := 16
const SHADER := preload("res://shaders/world3d/grass.gdshader")
enum {NONE, LAWN, MEADOW, TALL}
## [tufts on a cell, least height, most height, how long the patch is for the shader]
const KINDS := [[0, 0.0, 0.0, 0.0], [5, 0.10, 0.20, 0.0], [14, 0.14, 0.32, 0.6], [26, 0.48, 0.88, 1.5]]
const HEADS := 0.09  # share of the tufts of long grass that carry a seed head
const NEAR := 7.5  # cells from the hero within which every blade is there; beyond, a tuft has fewer and wider ones
const LIGHT := 2  # up to this quality step every tuft has fewer and wider blades, near and far: the picture is too coarse to tell
const UNDER := 0.2  # share of its tufts that a place wholly behind crowns keeps: what glints through between the leaves
const CLEAR := 6.0  # units on the screen round the hero where nothing is left out: crowns open there
const TALL_FROM := 1.0  # a tuft whose patch is longer stands high enough to show how its blades bend
const BESIDE := 12  # tufts more on each side of a cell where a field ends
const RAMP := 0.85  # cells over which a patch falls to what lies round it

var ground: Ground3D
var material := ShaderMaterial.new()
var density := -1.0  # share of the tufts that are drawn, 0 to 1. Below 0: as the quality step says
var _parts := {}  # part (cell / 8) -> [MultiMeshInstance3D of the tufts, of the seed heads or null, highest kind, is it near]
var _look_at := NONE_YET  # where the hero was when near and far were told apart
var _todo := {}  # part -> null or {i, kinds, list}
var _lists := {}  # MultiMeshInstance3D of a part -> its tufts by the quarter they stand in, each as it lies in the buffer, their places from _home on
var _together := {}  # mesh -> MultiMeshInstance3D: the tufts of all parts in the picture (show_only)
var _new := false
var _behind := {}  # part -> [which chunks with trees were known, how much of each quarter lies behind crowns]
var _home := Vector2i(1 << 30, 0)  # the part from which _lists are reckoned
var _lengths := {}  # cell -> kind, for the parts in work

const NONE_YET := Vector2(1e9, 1e9)
static var _tufts: Array[ArrayMesh] = []


func _init(the_ground: Ground3D) -> void:
	ground = the_ground
	name = "Grass"
	material.shader = SHADER


func ask(chunk: Vector2i) -> void:
	for y in 2:
		for x in 2:
			_todo[chunk * 2 + Vector2i(x, y)] = null


func drop(chunk: Vector2i) -> void:
	for y in 2:
		for x in 2:
			var part := chunk * 2 + Vector2i(x, y)
			_todo.erase(part)
			if _parts.has(part):
				_free(part)


func _free(part: Vector2i) -> void:
	for i in 2:
		if _parts[part][i] != null:
			_lists.erase(_parts[part][i])
			_parts[part][i].queue_free()
	_parts.erase(part)
	_behind.erase(part)
	_new = true


func busy() -> bool:
	return not _todo.is_empty()


func move() -> void:
	for mesh: Mesh in _together:
		_place(_together[mesh], _home)
	for p: Vector2i in _parts:
		for i in 2:
			if _parts[p][i] != null:
				_place(_parts[p][i], p)


func _place(node: Node3D, part: Vector2i) -> void:
	var q := part * PART - Iso3D.origin
	node.position = Vector3(q.x, 0.0, q.y)


## How much of the tufts is drawn now.
func share() -> float:
	return clampf(density if density >= 0.0 else lerpf(0.2, 1.0, float(Quality3D.now.get("grass", 1.0))), 0.0, 1.0)  # (the lowest step keeps a thin one: long patches must be seen)


## Every frame. `budget`: script time in microseconds, 0 = until all is done.
func work(middle: Vector2, budget: int) -> void:
	var t0 := Time.get_ticks_usec()
	if middle.distance_squared_to(_look_at) > 1.0:
		_look_at = middle
		for p: Vector2i in _parts:
			_choose(p)
	while not _todo.is_empty():
		var best := Vector2i.ZERO
		var least := INF
		for p: Vector2i in _todo:
			var d := -1.0 if _todo[p] != null else (Vector2(p * PART) + Vector2(4, 4)).distance_squared_to(middle)
			if d < least:
				least = d
				best = p
		while not _work(best):
			if budget > 0 and Time.get_ticks_usec() - t0 > budget:
				return
		if budget > 0 and Time.get_ticks_usec() - t0 > budget:
			return


const SIDE := PART + 2


## A small piece of a part: the kinds of a few cells, then the tufts of a few cells. True when it is done.
func _work(part: Vector2i) -> bool:
	var corner := part * PART
	if _todo[part] == null:
		var none := PackedByteArray()
		none.resize(SIDE * SIDE)
		_todo[part] = {"i": 0, "kinds": none, "turf": none.duplicate(), "most": 0, "lists": [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()]}
	var job: Dictionary = _todo[part]
	var i: int = job.i
	if i < SIDE * SIDE:
		var kinds: PackedByteArray = job.kinds
		var turf: PackedByteArray = job.turf
		for n in 3:
			if i + n < SIDE * SIDE:
				var cell := corner + Vector2i((i + n) % SIDE - 1, (i + n) / SIDE - 1)
				var on := ground.is_turf(cell)
				turf[i + n] = 1 if on else 0
				kinds[i + n] = int(ground.length_at.call(cell)) if on else NONE
		job.kinds = kinds
		job.turf = turf
		job.i = i + 3 if i + 3 < SIDE * SIDE else SIDE * SIDE
		return false
	i -= SIDE * SIDE
	if i < PART * PART:
		_cell(job, corner, Vector2i(i % PART, i / PART))
		job.i += 1
		return false
	_todo.erase(part)
	_make(part, job.lists, job.most)
	return true


func _cell(job: Dictionary, corner: Vector2i, q: Vector2i) -> void:
	var kinds: PackedByteArray = job.kinds
	var turf: PackedByteArray = job.turf
	var here := (q.y + 1) * SIDE + q.x + 1
	var kind := kinds[here]
	if kind == NONE:
		return
	job.most = maxi(job.most, kind)
	var rim := 0.0
	for d: int in [-SIDE - 1, -SIDE, -SIDE + 1, -1, 1, SIDE - 1, SIDE, SIDE + 1]:
		if turf[here + d] == 0:
			rim = 1.0
	if q.x == 0 or q.y == 0 or q.x == PART - 1 or q.y == PART - 1:
		rim = 1.0  # (the land beyond may not have been there yet)
	var about: Array = KINDS[kind]
	var cell := corner + q
	var many: int = about[0]
	var seed_ := hash(cell)
	var first := Vector2(float(seed_ & 0xFFFF), float((seed_ >> 16) & 0xFFFF)) / 65536.0
	# how far each side is from lower grass: the 2D game lets long blades fall over a cell there
	var low := [kinds[here - 1] < kind, kinds[here + 1] < kind, kinds[here - SIDE] < kind, kinds[here + SIDE] < kind]
	var on_field := Crops3D.field_cells(ground.world.generator, cell) if kind == MEADOW and ground.world != null else {}
	var field := on_field.has(cell)
	if field:  # long grass leans against the bank of a field, here thick, there thin
		for w in 4:
			var way: Vector2i = [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP][w]
			if on_field.has(cell + way):
				continue
			for n in BESIDE:
				var die := fposmod(first.x * 5.7 + n * 0.6180340 + w * 0.29, 1.0)
				var s := (n + fposmod(first.y * 3.1 + n * 0.7548777, 1.0)) / BESIDE
				var thick := 0.5 + 0.5 * sin((cell.x + cell.y + s) * 1.7 + 2.0 * sin(cell.x * 0.9 - cell.y * 0.7))
				var p := Vector2(0.5, 0.5) + Vector2(way) * (0.5 - (Crops3D.BANK + 0.07) * die) + Vector2(way.y, way.x).abs() * (s - 0.5)
				var list: PackedFloat32Array = job.lists[n & 3]
				list.append_array([1.0, 0.0, 0.0, q.x + p.x, 0.0, 1.0, 0.0, Ground3D.TURF * 0.5, 0.0, 0.0, 1.0, q.y + p.y,
					lerpf(0.13, 0.22, die) + 0.15 * thick * fposmod(die * 7.3, 1.0), fposmod(die * 13.7, 1.0), 0.0, 0.45])
				job.lists[n & 3] = list
	for n in many:
		# (the R2 row: evenly strewn, without lines or lumps, begun elsewhere in every cell)
		var x := fposmod(first.x + n * 0.7548777, 1.0)
		var z := fposmod(first.y + n * 0.5698403, 1.0)
		if field and Crops3D.in_earth(on_field, Vector2(cell) + Vector2(x, z)):
			continue
		var dice := fposmod(first.x * 7.3 + n * 0.6180340, 1.0)
		var high := lerpf(about[1], about[2], dice * dice)
		var patch: float = about[3]
		if kind > LAWN:
			var ramp := 1.0
			for side in 4:
				if low[side]:
					var far := [x, 1.0 - x, z, 1.0 - z][side] as float
					ramp = minf(ramp, far / RAMP)
			if ramp < 1.0:
				ramp = ramp * ramp * (3.0 - 2.0 * ramp)
				var beside: Array = KINDS[kind - 1]
				high = lerpf(lerpf(beside[1], beside[2], dice), high, ramp)
				patch = lerpf(beside[3], patch, ramp)
		var into := 4 if patch > 0.4 and fposmod(dice * 57.31 + first.y, 1.0) < HEADS else n & 3
		var list: PackedFloat32Array = job.lists[into]
		list.append_array([1.0, 0.0, 0.0, q.x + x, 0.0, 1.0, 0.0, Ground3D.TURF * 0.5, 0.0, 0.0, 1.0, q.y + z, high, dice, rim, patch])
		job.lists[into] = list


func _make(part: Vector2i, lists: Array, most: int) -> void:
	if _parts.has(part):
		_free(part)
	var all := PackedFloat32Array()
	for i in 4:
		all.append_array(lists[i])
	if all.is_empty():
		return
	_parts[part] = [_node(part, all, tuft(most), most), null, most, true]
	if not lists[4].is_empty():
		_parts[part][1] = _node(part, lists[4], tuft(4), most)
	_choose(part)


func _node(part: Vector2i, list: PackedFloat32Array, mesh: ArrayMesh, most: int) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = list.size() / 16
	mm.buffer = list
	var least := 0.0
	var highest := 0.0
	if ground.land_at.is_valid():  # (what the land does under it: only the chip knows it of every blade)
		for i in 25:
			var h := ground.height_at(Vector2(part * PART) + Vector2(i % 5, i / 5) * PART * 0.25)
			least = minf(least, h - 0.3)
			highest = maxf(highest, h + 0.3)
	mm.custom_aabb = AABB(Vector3(-0.2, least, -0.2), Vector3(PART + 0.4, highest - least + float(KINDS[most][2]) * 1.5 + 0.1, PART + 0.4))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	_place(node, part)
	if _home.x == 1 << 30:
		_home = part
	var own: Array[PackedFloat32Array] = []  # by quarter, then those of tall patches by quarter
	for i in 8:
		own.append(PackedFloat32Array())
	for k in range(0, list.size(), 16):
		var one := list.slice(k, k + 16)
		var quarter := int(one[3] >= PART / 2.0) + 2 * int(one[11] >= PART / 2.0) + 4 * int(one[15] > TALL_FROM)
		one[3] += (part.x - _home.x) * PART
		one[11] += (part.y - _home.y) * PART
		own[quarter].append_array(one)
	_lists[node] = own
	_new = true
	return node


## The parts in this picture (ScreenSieve, of the world's cells) drawn together, one MultiMesh for each kind of tuft: a town's lawns are many
## small parts. Their own nodes are not drawn from then on. `plants`: whose crowns hide what lies behind them; `covers`: the houses that do.
func show_only(picture: Rect2, plants: Plants3D = null, covers: Array[ScreenSieve.Cover] = []) -> void:
	_new = false
	var lists := {}
	var boxes := {}
	for part: Vector2i in _parts:
		for i in 2:
			var node: MultiMeshInstance3D = _parts[part][i]
			if node == null:
				continue
			node.visible = false
			var mm := node.multimesh
			var box := mm.custom_aabb
			box.position += Vector3(part.x * PART, 0.0, part.y * PART)
			if mm.visible_instance_count == 0 or not picture.intersects(ScreenSieve.frame(box)):
				continue
			var hidden: PackedFloat32Array = _behind_crowns(part, plants) if plants != null else PackedFloat32Array([0, 0, 0, 0])
			for k in 8:
				var q := k & 3
				var own: PackedFloat32Array = _lists[node][k]
				var mesh := tuft(6) if k > 3 and mm.mesh == tuft(5) else mm.mesh
				var part_box := AABB(box.position + Vector3((q & 1) * PART * 0.5, 0.0, (q >> 1) * PART * 0.5), box.size - Vector3(PART * 0.5, 0.0, PART * 0.5))
				if own.is_empty():
					continue
				var frame := ScreenSieve.frame(part_box)
				if not picture.intersects(frame) or ScreenSieve.behind(part_box, covers).any(func(c: ScreenSieve.Cover) -> bool: return c.solid()):
					continue
				var middle := Vector2(part * PART) + Vector2((q & 1) + 0.5, (q >> 1) + 0.5) * PART * 0.5
				var keep := lerpf(1.0, UNDER, hidden[q] * smoothstep(CLEAR, CLEAR + 2.0, ScreenSieve.on_screen(Vector3(middle.x - _look_at.x, 0.0, middle.y - _look_at.y)).length()))
				var tufts := own.slice(0, ceili(own.size() / 16.0 * share() * keep) * 16)
				if not picture.encloses(frame):
					tufts = _inside(tufts, picture, box.position.y, box.end.y)
				if tufts.is_empty():
					continue
				if not lists.has(mesh):
					lists[mesh] = PackedFloat32Array()
					boxes[mesh] = AABB(box.position - Vector3(_home.x * PART, 0.0, _home.y * PART), box.size)
				boxes[mesh] = (boxes[mesh] as AABB).merge(AABB(box.position - Vector3(_home.x * PART, 0.0, _home.y * PART), box.size))
				lists[mesh].append_array(tufts)
	for mesh: Mesh in _together:
		_together[mesh].visible = lists.has(mesh)
	for mesh: Mesh in lists:
		if not _together.has(mesh):
			var made := MultiMesh.new()
			made.transform_format = MultiMesh.TRANSFORM_3D
			made.use_custom_data = true
			made.mesh = mesh
			var node := MultiMeshInstance3D.new()
			node.multimesh = made
			node.material_override = material
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(node)
			_together[mesh] = node
		_place(_together[mesh], _home)
		_together[mesh].multimesh.custom_aabb = boxes[mesh]
		Plants3D.fill(_together[mesh].multimesh, lists[mesh], 16)


const REACH := 0.8  # how far a tuft reaches to the sides in any wind


## Those of these tufts that stand in the picture. `low`, `high`: between these heights they all lie.
func _inside(tufts: PackedFloat32Array, picture: Rect2, low: float, high: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var home := Vector3(_home.x * PART, 0.0, _home.y * PART)
	for k in range(0, tufts.size(), 16):
		var p := ScreenSieve.on_screen(Vector3(tufts[k + 3], 0.0, tufts[k + 11]) + home)
		if p.x > picture.position.x - REACH and p.x < picture.end.x + REACH and p.y + high * ScreenSieve.UP.y > picture.position.y - REACH and p.y + low * ScreenSieve.UP.y < picture.end.y + REACH:
			out.append_array(tufts.slice(k, k + 16))
	return out


## How much of each quarter of a part (0 to 1) the camera cannot see for crowns. Reckoned again only when a chunk of trees before it came or went.
func _behind_crowns(part: Vector2i, plants: Plants3D) -> PackedFloat32Array:
	var chunk := Vector2i(floori(part.x / 2.0), floori(part.y / 2.0))
	var known := 0
	for i in 4:
		known |= int(plants.has(chunk + Vector2i(i & 1, i >> 1))) << i
	var was: Array = _behind.get(part, [])
	if not was.is_empty() and was[0] == known:
		return was[1]
	var crowns: Array[Rect2] = []
	for i in 4:
		crowns.append_array(plants.crowns(chunk + Vector2i(i & 1, i >> 1)))
	var out := PackedFloat32Array([0, 0, 0, 0])
	if not crowns.is_empty():
		for q in 4:
			for k in 9:
				var place := (Vector2(part) + Vector2(q & 1, q >> 1) * 0.5 + Vector2(k % 3 + 0.5, k / 3 + 0.5) / 6.0) * PART
				var p := ScreenSieve.on_screen(Vector3(place.x, ground.height_at(place), place.y))
				for c in crowns:
					if ((p - c.position) / c.size).length_squared() < 1.0:
						out[q] += 1.0 / 9.0
						break
	_behind[part] = [known, out]
	return out


func is_new() -> bool:
	return _new


## Near the hero all blades of a tuft, further out the light one; and as many tufts as the quality step wants.
func _choose(part: Vector2i) -> void:
	var p: Array = _parts[part]
	var off := (_look_at - Vector2(part * PART)).clamp(Vector2.ZERO, Vector2.ONE * PART) + Vector2(part * PART) - _look_at
	var light := Quality3D.step >= 0 and Quality3D.step <= LIGHT
	var near := off.length() < NEAR + (1.0 if p[3] else 0.0) and share() > 0.7 and not light
	var mm: MultiMesh = p[0].multimesh
	var mesh := tuft(int(p[2]) if near else 0 if not light else 5)
	if mm.mesh != mesh:
		mm.mesh = mesh
	_new = _new or bool(p[3]) != near or mm.visible_instance_count != ceili(mm.instance_count * share())
	p[3] = near
	mm.visible_instance_count = ceili(mm.instance_count * share())
	if p[1] != null:
		p[1].multimesh.visible_instance_count = ceili(p[1].multimesh.instance_count * share())


## The quality step changed.
func thin() -> void:
	for p: Vector2i in _parts:
		_choose(p)


## Tufts and triangles that are there (not all of them on the screen).
func count() -> Vector2i:
	var n := Vector2i.ZERO
	for p: Vector2i in _parts:
		for i in 2:
			if _parts[p][i] != null:
				var mm: MultiMesh = _parts[p][i].multimesh
				n += Vector2i(mm.visible_instance_count, mm.visible_instance_count * (mm.mesh as ArrayMesh).surface_get_array_index_len(0) / 3)
	return n


## The meshes: 0 a tuft further away (nine blades of one triangle), LAWN (eight of one), MEADOW and TALL (eight of two: they can
## bend), 4 a stalk with its seed head, 5 the light one (LIGHT: five of one), 6 where a patch is tall (four of two).
static func tuft(what: int) -> ArrayMesh:
	if _tufts.is_empty():
		_tufts = [_blades(9, false, 1.25, 1.06), _blades(8, false, 1.1), _blades(8, true, 1.0), _blades(8, true, 1.0), _head(), _blades(5, false, 2.05, 1.03), _blades(4, true, 1.85)]
	return _tufts[what]


static func _blades(many: int, bend: bool, wide: float, light := 1.0) -> ArrayMesh:
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in many:
		var a := i * 2.39996
		var foot := Vector3(cos(a), 0.0, sin(a)) * 0.34 * sqrt((i + 0.5) / many)
		var lean := Vector2(fposmod(a / TAU + rng.randf_range(-0.1, 0.1), 1.0), rng.randf())
		var first := at.size()
		for c: Vector2 in ([Vector2(-1, 0), Vector2(1, 0), Vector2(0.9, 0.55), Vector2(0, 1)] if bend else [Vector2(-1, 0), Vector2(1, 0), Vector2(0, 1)]):
			at.append(foot)
			uv.append(c)
			uv2.append(lean)
		idx.append_array([first, first + 1, first + 2])
		if bend:
			idx.append_array([first, first + 2, first + 3])
	var more := PackedFloat32Array()
	for i in at.size():
		more.append_array([0.0, 0.0, wide, light])
	return _made(at, uv, uv2, more, idx)


static func _head() -> ArrayMesh:
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var more := PackedFloat32Array()
	for row: Array in [[0.0, 0.007], [0.5, 0.006], [0.80, 0.005], [0.88, 0.017], [1.0, 0.0]]:
		for side: float in ([-1.0, 1.0] if row[1] > 0.0 else [0.0]):
			at.append(Vector3.ZERO)
			uv.append(Vector2(side, row[0]))
			uv2.append(Vector2(0.3, 0.4))
			more.append_array([1.0, row[1], 1.0, 1.0])
	return _made(at, uv, uv2, more, PackedInt32Array([0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4, 4, 5, 6, 5, 7, 6, 6, 7, 8]))


static func _made(at: PackedVector3Array, uv: PackedVector2Array, uv2: PackedVector2Array, more: PackedFloat32Array, idx: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_CUSTOM0] = more
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return m


## Which grass the 2D game has on a cell of the world: TerrainArt.grass_tile told without its pictures.
static var _wild: FastNoiseLite


static func world_length(world: WorldMap, cell: Vector2i) -> int:
	var gen := world.generator
	match world.view_tile(cell):
		WorldGenerator.Tile.TALL_GRASS:
			return TALL
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL:
			return NONE
		WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TREE:
			if TerrainArt._kept_short(gen, cell):  # (a clearing round a plant to gather, or nobody sees it)
				return NONE if Foraging.plant_at(gen, cell) != "" else LAWN
			if gen.biome_at(cell) == WorldGenerator.Biome.MEADOW and TerrainArt.town_at(gen, cell) == null:
				if _wild == null:
					_wild = FastNoiseLite.new()
					_wild.seed = 12
					_wild.frequency = 0.07
					_wild.fractal_octaves = 3
				if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.skirt(cell) < 1.7:
					return TALL if gen.cell_random(cell, 166) < 0.22 else MEADOW  # (round the rock of a waterfall)
				var n := _wild.get_noise_2dv(Vector2(cell))  # rough and grazed places, here and there a stand of high grass
				if n > 0.34:
					return TALL
				if n > -0.10 or TerrainArt._v4_is_long(gen, cell):
					return MEADOW
	return MEADOW if Crops3D.by_field(gen, cell) else LAWN  # (nobody mows along a field)
