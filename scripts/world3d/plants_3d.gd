class_name Plants3D
extends Node3D
## All that grows in the running game, drawn with one MultiMesh for each kind and mesh, whatever number of chunks it stands in
## (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4). Each chunk's plants lie packed by squares of TILE cells; when the camera has moved a
## little, look() puts together the squares and the trees that it sees. The trees nearest to the hero have their fine mesh, as many as the
## quality step allows (things.json, "near"); all throw the shadow of the middle one (or of their far card), also from
## outside the picture.

const TILE := 1  # cells
const MOVE := 0.8  # units the camera may go before it is chosen again what to draw
const ROUND := 1.1  # so much further than the picture reaches it is chosen (the small things and the grass follow a frame or two later)
const AGAIN := 2.0  # seconds after which that is done anyhow: the sun goes round
const WIDE := 0.35  # how far a flower or a bush reaches over the edge of its square
const HIGH := 0.9  # and how high
const FAR_OUT := 26.0  # a chunk whose middle lies so far outside the picture shows nothing in it, no shadow either
const SPARE := 32  # room for so many more plants before a MultiMesh grows
const CORNERS: Array[Vector2] = [Vector2(0.15, 0.15), Vector2(0.85, 0.15), Vector2(0.15, 0.85), Vector2(0.85, 0.85), Vector2(0.5, 0.5)]
const FEET := "Feet"
const FRONT := " front"  # the end of the name of what may stand before the hero (FrontLayer draws it)
const LIGHT := 2  # up to this quality step trees are drawn without the wood on their far side, and those hardly seen with fewer twigs
const TURNS := 0.6  # a tree is never turned further than this (PieceLayer._turn)
const RIBBON := 55  # the layer of the twigs (leaf.gdshader)
const YOUNG := "_young"
const GLIMPSE := 5  # so many of the 16 points of its crown may be seen then: every second twig is drawn
const DENSE := 8  # on those steps the trees nearest to the middle have all their twigs, so many; in a grove the others have every second, wider
## " light1", " light2", " light3" -> how much of what is seen of a tree, of a bed or a bush, its leaves, wood and flowers must make up (tools/world3d/leaves_seen.gd: a third to a half
## of them do for nearly all; of a bed after thin_bed). 3: a bed behind a crown, of which only glints come through (Grass3D leaves out four of five tufts there).
const SEEN := {1: [0.96, 0.96], 2: [0.87, 0.96], 3: [0.88, 0.70]}
const SEEN_AGED := 0.91  # the same for young and old trees, which have this one mesh at every distance
const TRUNK := 0.08  # of a tree's height: so far up no wood that is seen is left out
const BED_WIDER := 1.18
const SEEN_FILE := "res://assets/world3d/pieces/leaves_seen.res"
const CLEAR := 6.0  # units on the screen round the hero where crowns open: nothing there counts as hidden
const SUN_ON_LEAVES := 4  # from this quality step on a tree's shadow is that of its leaves (the middle mesh), below it that of its flat picture (the far card)

var hero := Vector3.INF  # where he stands: what may hide him goes see-through
var front := Rect2()  # where on the screen (ScreenSieve) the trees are that FrontLayer draws
var fronts: Array[AABB] = []  # and what may be soon, in units (ShadowKeeper)
var gone := {}  # cells whose tree is not drawn here: it is felled, or FelledTrees draws it
var bare := {}  # those of them whose stump is gone too: nor is the dark at their foot
var others: Array = []  # [foot in the scene, how far to the sides, how high]: what FelledTrees draws and may stand before the hero
var _chunks := {}  # chunk -> {tile -> [{id -> PackedFloat32Array}, its box in cells of the world, that on the screen, the houses that can hide it, 1 = behind crowns]}
var _behind := {}  # chunk -> which chunks before it were known when that was reckoned
var _trees := {}  # chunk -> [[piece, foot, how far its crown reaches, how high, its packed place, how many common trees it is as heavy as]]
var _kinds := {}  # name of the drawn thing -> MultiMeshInstance3D
var _home := Vector2i(1 << 30, 0)  # the chunk that this node lies on
var _seen_from := Transform3D(Basis.IDENTITY, Vector3.INF)
var _seen_size := Vector2.ZERO
var _dirty := false
var _step := -1
var _since := 0.0
var _covers_for := -1
var _solid := 0

static var _seen := {}  # SEEN_FILE
static var _light := {}  # [plant, level of SEEN] -> its mesh for the lower quality steps
static var _sizes := {}  # tree -> how far it reaches to the sides, how high


## `plants`: piece -> Array of Transform3D, places in the chunk. `feet`: piece -> how wide the dark at its foot is.
func set_chunk(chunk: Vector2i, plants: Dictionary, feet: Dictionary, lift: float) -> void:
	drop(chunk)
	if plants.is_empty():
		return
	if _home.x == 1 << 30:
		_home = chunk
	var off := Vector2((chunk - _home) * 16)
	var tiles := {}
	var trees: Array = []
	for id: String in plants:
		for t: Transform3D in plants[id]:
			var tile := Vector2i(floori((t.origin.x + 0.5) / TILE), floori((t.origin.z + 0.5) / TILE))
			if not tiles.has(tile):
				tiles[tile] = {}
			var here: Dictionary = tiles[tile]
			var at := t
			at.origin += Vector3(off.x, 0.0, off.y)
			if is_tree(id):
				var alone := {}
				pack(alone, id, at)
				var big := size_of(id) * t.basis.x.length()
				trees.append([id, at.origin, big.x, big.y, alone[id], weight(id)])
			else:
				pack(here, id, at)
			pack(here, FEET, Transform3D(Basis.from_scale(Vector3.ONE * float(feet.get(id, 1.0)) * t.basis.x.length()), at.origin + Vector3.UP * lift))
	for tile: Vector2i in tiles:
		var foot: float = (tiles[tile][FEET] as PackedFloat32Array)[7]
		var box := AABB(Vector3(chunk.x * 16 + tile.x * TILE - WIDE, foot, chunk.y * 16 + tile.y * TILE - WIDE), Vector3(TILE + WIDE * 2.0, HIGH, TILE + WIDE * 2.0))
		for id: String in tiles[tile]:
			if is_solid(id):  # (as tall and as wide as it is)
				var big: Array = Pieces3D.about()[id].size
				var side := maxf(big[0], big[2]) * 0.7
				box = box.merge(AABB(Vector3(chunk.x * 16 + tile.x * TILE - side, foot, chunk.y * 16 + tile.y * TILE - side), Vector3(TILE + side * 2.0, float(big[1]) * 1.4, TILE + side * 2.0)))
		tiles[tile] = [tiles[tile], box, ScreenSieve.frame(box), null, 0]
	_chunks[chunk] = tiles
	_trees[chunk] = trees
	_dirty = true


func drop(chunk: Vector2i) -> void:
	_dirty = _chunks.erase(chunk) or _dirty
	_behind.erase(chunk)
	_trees.erase(chunk)


static func pack(here: Dictionary, id: String, t: Transform3D) -> void:
	if not here.has(id):
		here[id] = PackedFloat32Array()
	var b := t.basis
	here[id].append_array(PackedFloat32Array([b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z]))


## The cell that a tree of _trees stands on.
func _cell_of(tree: Array) -> Vector2i:
	return Vector2i(floori((tree[1] as Vector3).x + 0.5), floori((tree[1] as Vector3).z + 0.5)) + _home * 16


func _is_gone(tree: Array) -> bool:
	return not gone.is_empty() and gone.has(_cell_of(tree))


## These cells' trees are not drawn from now on; what they hid is there again.
func leave_out(cells: Dictionary, without_foot := {}) -> void:
	if cells.hash() == gone.hash() and without_foot.hash() == bare.hash():
		return
	gone = cells.duplicate()
	bare = without_foot.duplicate()
	for list: Array in _trees.values():
		for tree: Array in list:
			if tree.size() > 7:
				tree[7] = -1
	_behind.clear()
	_dirty = true


## The tree that grows on a cell, felled or not: [its piece, how it stands in the scene], or [] while its chunk is not there.
func tree_on(cell: Vector2i) -> Array:
	for tree: Array in _trees.get(Vector2i((Vector2(cell) / 16.0).floor()), []):
		if _cell_of(tree) == cell:
			var p: PackedFloat32Array = tree[4]
			return [tree[0], _unpacked(p, 0)]
	for tile: Array in _chunks.get(Vector2i((Vector2(cell) / 16.0).floor()), {}).values():
		for id: String in tile[0]:
			if is_solid(id):
				var list: PackedFloat32Array = tile[0][id]
				for i in range(0, list.size(), 12):
					if Vector2i(floori(list[i + 3] + 0.5), floori(list[i + 11] + 0.5)) + _home * 16 == cell:
						return [id, _unpacked(list, i)]
	return []


func _unpacked(p: PackedFloat32Array, i: int) -> Transform3D:
	return Transform3D(Basis(Vector3(p[i], p[i + 4], p[i + 8]), Vector3(p[i + 1], p[i + 5], p[i + 9]), Vector3(p[i + 2], p[i + 6], p[i + 10])), Vector3(p[i + 3], p[i + 7], p[i + 11]) + Iso3D.place(_home * 16, 0.0))


## Packed places without those of these cells.
func _left(list: PackedFloat32Array, without: Dictionary) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for i in range(0, list.size(), 12):
		if not without.has(Vector2i(floori(list[i + 3] + 0.5), floori(list[i + 11] + 0.5)) + _home * 16):
			out.append_array(list.slice(i, i + 12))
	return out


## Young and old trees are few: all of a kind are drawn with one mesh.
static func aged(id: String) -> bool:
	return id.ends_with(YOUNG) or id.ends_with("_old")


static func is_tree(id: String) -> bool:
	return not (id.contains("bush") or id.contains("bed") or id == FEET or is_solid(id))


## A plant of the owner's own models, with its picture on it instead of leaves (de_: the desert's). It is drawn as a bush is, and throws a shadow.
static func is_solid(id: String) -> bool:
	return id.begins_with("de_")


## How many common trees one of these is as heavy as to draw (a willow: five).
static func weight(id: String) -> int:
	return maxi(1, roundi(float((Pieces3D.about()[id].lod as Array)[0]) / 6000.0)) if Pieces3D.about().has(id) else 1


## What a plant is made of, each part as the corners of its triangles: a card, a flower, a twig, or one triangle of wood.
static func units(id: String, a: Array) -> Array[PackedInt32Array]:
	var out: Array[PackedInt32Array] = []
	if a.size() <= Mesh.ARRAY_COLOR or a[Mesh.ARRAY_COLOR] == null:
		return out
	var was: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	if not is_tree(id):
		for i in range(0, was.size(), 6):  # (each of them is a card of two triangles)
			out.append(was.slice(i, i + 6))
		return out
	var layers: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var last := -1  # the highest corner of the twig so far: its triangles share corners and lie together
	var on := false
	for i in range(0, was.size(), 3):
		var three := was.slice(i, i + 3)
		var ribbon := floori(layers[three[0]].a * 64.0) == RIBBON
		if on and ribbon and mini(three[0], mini(three[1], three[2])) <= last:
			out[-1].append_array(three)
		else:
			out.append(three)
			last = -1
		on = ribbon
		last = maxi(last, maxi(three[0], maxi(three[1], three[2])))
	return out


## What is left of the foot of a trunk after the first `from` units, as far as anybody sees it: there every hole shows, for no leaves hang before it.
static func _trunk(id: String, a: Array, parts: Array[PackedInt32Array], order: PackedInt32Array, from: int, share: PackedByteArray) -> PackedInt32Array:
	var out := PackedInt32Array()
	var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var layers: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var high := Pieces3D.mesh_of(id, 1).get_aabb().end.y * TRUNK
	for k in range(from, order.size()):
		if share[k - 1] == 0:
			break
		var three := parts[order[k]]
		if floori(layers[three[0]].a * 64.0) != RIBBON and maxf(at[three[0]].y, maxf(at[three[1]].y, at[three[2]].y)) < high:
			out.append(order[k])
	return out


## The middle mesh of a plant without what the camera, which never turns, does not see however the plant is turned: `level` says how much of the picture may be
## missing (SEEN). What stays is as it was, so it looks the same.
static func light_mesh(id: String, level: int) -> ArrayMesh:
	var key := [id, level]
	if _light.has(key):
		return _light[key]
	var whole := Pieces3D.mesh_of(id, 1) as ArrayMesh
	if _seen.is_empty() and ResourceLoader.exists(SEEN_FILE):
		_seen = load(SEEN_FILE).get_meta("cards")
	var about: Array = _seen.get(id, [])
	var a := whole.surface_get_arrays(0)
	if about.is_empty() or not fits(a, about):  # (seen once, without a screen: then the whole mesh)
		return whole
	thin_bed(id, a)
	var parts := units(id, a)
	var share: PackedByteArray = about[3]
	var most := 1
	while most < share.size() and share[most - 1] > (1.0 - (SEEN_AGED if level == 1 and aged(id) else float((SEEN[level] as Array)[0 if is_tree(id) else 1]))) * 200.0:
		most += 1
	var stay := (about[2] as PackedInt32Array).slice(0, most)
	if is_tree(id):
		stay.append_array(_trunk(id, a, parts, about[2], most, share))
	stay.sort()
	var idx := PackedInt32Array()
	for i in stay:
		idx.append_array(parts[i])
	a[Mesh.ARRAY_INDEX] = idx
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_light[key] = made
	return made


## A flower bed or a bush with two of every three of its leaves and flowers, each a little larger. (A town has two hundred beds in the picture: a fifth of all
## its triangles.)
static func thin_bed(id: String, a: Array) -> void:
	if is_tree(id):
		return
	var was: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var idx := PackedInt32Array()
	for i in range(0, was.size(), 6):  # (each of them is a card of two triangles)
		if i / 6 % 3 != 2:
			idx.append_array(was.slice(i, i + 6))
	var wide: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
	for i in wide.size():
		wide[i].x *= BED_WIDER
	a[Mesh.ARRAY_TEX_UV2] = wide
	a[Mesh.ARRAY_INDEX] = idx


## Is this the mesh that the list was made for?
static func fits(a: Array, about: Array) -> bool:
	return a.size() > Mesh.ARRAY_COLOR and a[Mesh.ARRAY_COLOR] != null and (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() == int(about[0]) and hash(a[Mesh.ARRAY_INDEX]) == int(about[1])


static func size_of(id: String) -> Vector2:
	if not _sizes.has(id):
		var box := Pieces3D.mesh_of(id, 1).get_aabb()
		_sizes[id] = Vector2(maxf(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z)), box.end.y)
	return _sizes[id]


## Every frame, after the camera has moved. `wide`: the picture's width for its height; `sun_way`: where the sunlight goes, zero = no live sun; `covers`: the
## houses that may hide something, others whenever `covers_for` is another number. True when it was chosen again what to draw.
func look(cam: Camera3D, wide: float, sun_way: Vector3, delta := 0.0, covers: Array[ScreenSieve.Cover] = [], covers_for := 0) -> bool:
	if _home.x == 1 << 30:
		_home = Iso3D.origin / 16
	position = Iso3D.place(_home * 16, 0.0)
	var from := cam.transform.translated(-position)
	var half := Vector2(cam.size * 0.5 * wide, cam.size * 0.5)
	_since += delta
	var solid := covers_for * 31
	for i in covers.size():
		solid = solid * 2 + int(covers[i].solid())
	if solid == _solid and _since < AGAIN and not _dirty and _step == Quality3D.step and from.origin.distance_squared_to(_seen_from.origin) < MOVE * MOVE and half.x <= _seen_size.x and half.y <= _seen_size.y and half.x > _seen_size.x * 0.9:
		return false
	_solid = solid
	_dirty = false
	_since = 0.0
	_step = Quality3D.step
	_seen_from = from
	_seen_size = half * 1.02
	front = Rect2()
	fronts = []
	var lists := gather(from.affine_inverse(), _seen_size + Vector2.ONE * ROUND, sun_way, covers, covers_for)
	for key: String in _kinds:
		if not lists.has(key):
			_kinds[key].visible = false
	for key: String in lists:
		_draw_kind(key, lists[key])
	return true


## The trees round a place of the scene, the nearest first: [their foot, how far the crown reaches, how high it is] (AmbientLife).
func trees_near(at: Vector3, far: float) -> Array:
	var out: Array = []
	for chunk: Vector2i in _trees:
		for t: Array in _trees[chunk]:
			var foot: Vector3 = t[1] + position
			var d := Vector2(foot.x - at.x, foot.z - at.z).length()
			if d < far and not String(t[0]).contains("pine") and not _is_gone(t):
				out.append([foot, t[2], t[3], d])
	out.sort_custom(func(a: Array, b: Array) -> bool: return a[3] < b[3])
	return out


## The picture as it was chosen for, on the screen (ScreenSieve), of the world's cells: [middle, half its size].
func picture() -> Array:
	var at := _seen_from.origin + Vector3(_home.x * 16 + 0.5, 0.0, _home.y * 16 + 0.5)
	return [ScreenSieve.on_screen(at), _seen_size + Vector2.ONE * ROUND]


## name of the drawn thing ("tr_oak_b 0": piece and mesh, "tr_oak_b sun" or "flat": its shadow) -> the packed places of all that is seen.
func gather(to_camera: Transform3D, half: Vector2, sun_way: Vector3, covers: Array[ScreenSieve.Cover], covers_for: int) -> Dictionary:
	var shown: Array = picture()
	var frame := Rect2(shown[0] - half, half * 2.0)
	var out := {}
	var full: Dictionary = PieceLayer.cfg().full
	var sun := sun_way.y < -0.05
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.2)  # (so far a shadow goes for each unit of height)
	var seen: Array = []
	var light := Quality3D.step >= 0 and Quality3D.step <= LIGHT
	var looked := false
	for chunk: Vector2i in _chunks:
		var off := Vector2((chunk - _home) * 16)
		if not _in(to_camera * Vector3(off.x + 8.0, 2.0, off.y + 8.0), half, Vector2.ONE * FAR_OUT):
			continue
		if light and _look_behind(chunk, not looked):
			looked = true
		for tile: Array in _chunks[chunk].values():
			if not frame.intersects(tile[2]):
				continue
			if tile[3] == null or _covers_for != covers_for:
				tile[3] = ScreenSieve.behind(tile[1], covers)
			if (tile[3] as Array).any(func(c: ScreenSieve.Cover) -> bool: return c.solid()):
				continue
			var few: bool = light and tile[4] == 1 and tile[2].get_center().distance_squared_to(frame.get_center()) > (CLEAR + 1.0) * (CLEAR + 1.0)
			for id: String in tile[0]:
				_more(out, id if id == FEET else id + (" 0" if Quality3D.step >= int(full.get(id.left(6), 3 if is_solid(id) else 0)) else " 1" if not light or is_solid(id) else " light3" if few else " light1"), tile[0][id] if gone.is_empty() or not (is_solid(id) or id == FEET) else _left(tile[0][id], bare if id == FEET else gone))
		for tree: Array in _trees[chunk]:
			if _is_gone(tree):
				continue
			var foot := to_camera * (tree[1] as Vector3)
			var side: float = tree[2]
			var low := foot.y - side * 0.5
			var top := foot.y + float(tree[3]) * 0.866 + side * 0.5
			if absf(foot.x) < half.x + side and low < half.y and top > -half.y:
				if tree.size() < 7:
					tree.append(null)
				if tree[6] == null or _covers_for != covers_for:
					var at: Vector3 = tree[1] + Vector3(_home.x * 16 + 0.5, 0.0, _home.y * 16 + 0.5)
					tree[6] = ScreenSieve.behind(AABB(at - Vector3(side, 0.0, side), Vector3(side * 2.0, tree[3], side * 2.0)), covers)
				if not (tree[6] as Array).any(func(c: ScreenSieve.Cover) -> bool: return c.solid()):
					var open := _open_points(tree, chunk, frame) if light else 16
					if open > GLIMPSE:
						seen.append([Vector2(foot.x, foot.y).length_squared(), tree])
					else:
						_more(out, String(tree[0]) + (" light1" if aged(tree[0]) else " light2") + _see(tree), tree[4])
			elif not sun:
				continue
			if sun and not String(tree[0]).ends_with(YOUNG):  # (a young one throws no shadow but that at its foot: a draw less for each kind)
				var tip := to_camera * ((tree[1] as Vector3) + fall * float(tree[3]))
				if maxf(foot.x, tip.x) > -half.x - side and minf(foot.x, tip.x) < half.x + side and minf(low, tip.y - side * 0.5) < half.y and maxf(top, tip.y + side * 0.5) > -half.y:
					_more(out, String(tree[0]) + (" sun" if Quality3D.step >= SUN_ON_LEAVES else " flat"), tree[4])
	for other: Array in others:
		_see([FRONT, other[0] - position, other[1], other[2]])
	_covers_for = covers_for
	seen.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var near := int((PieceLayer.cfg().near as Array)[clampi(Quality3D.step, 0, 5)])
	for i in seen.size():
		var s: Array = seen[i]
		near -= int(s[1][5])
		_more(out, String(s[1][0]) + (" 0" if near >= 0 else " 1" if not light else " light1" if i < DENSE or aged(s[1][0]) else " light2") + _see(s[1]), s[1][4])
	return out


## A tree that may come to stand before the hero until the next look is drawn so that it can go see-through.
func _see(tree: Array) -> String:
	if hero == Vector3.INF or not SeeThrough.reaches(tree[1], tree[2], tree[3], hero - position, 1.0 + ShadowKeeper.AHEAD):
		return ""
	fronts.append(FrontLayer.filled(tree[1] + position, tree[2], tree[3]))
	if not SeeThrough.reaches(tree[1], tree[2], tree[3], hero - position, 1.0):
		return ""
	front = FrontLayer.with(front, tree[1] + position, tree[2], tree[3])
	return FRONT


static func _in(p: Vector3, half: Vector2, reach: Vector2) -> bool:
	return absf(p.x) < half.x + reach.x and absf(p.y) < half.y + reach.y


static func _more(out: Dictionary, key: String, list: PackedFloat32Array) -> void:
	if list.is_empty():
		return
	if not out.has(key):
		out[key] = PackedFloat32Array()
	out[key].append_array(list)


func _draw_kind(key: String, list: PackedFloat32Array) -> void:
	var mi: MultiMeshInstance3D = _kinds.get(key)
	if mi == null:
		mi = _node(key)
		_kinds[key] = mi
		add_child(mi)
	var mm := mi.multimesh
	fill(mm, list)
	mi.visible = true
	mi.cast_shadow = _casts(key)
	if is_solid(key):
		mi.set_instance_shader_parameter("hole", 2.0)


## Puts these packed places into a MultiMesh, with some room to spare.
static func fill(mm: MultiMesh, list: PackedFloat32Array, each := 12) -> void:
	var n := list.size() / each
	if mm.instance_count < n or mm.instance_count > n * 2 + SPARE * 2:
		mm.instance_count = n + SPARE
	var last := list.slice(0, each)
	for i in mm.instance_count - n:  # (the room to spare lies on the first plant: the box round all of them stays small)
		list.append_array(last)
	mm.buffer = list
	mm.visible_instance_count = n


func _node(key: String) -> MultiMeshInstance3D:
	var before := key.ends_with(FRONT)
	key = key.trim_suffix(FRONT)
	var id := key.get_slice(" ", 0)
	var mi := MultiMeshInstance3D.new()
	mi.name = key + (FRONT if before else "")
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	if id == FEET:
		mm.mesh = PieceLayer.flat()
	elif key.contains(" light"):
		mm.mesh = light_mesh(id, int(key.right(1)))
	else:
		mm.mesh = Pieces3D.mesh_of(id, 0 if key.ends_with(" 0") else 2 if key.ends_with(" flat") else 1)
	mi.multimesh = mm
	mi.material_override = PieceLayer.spot() if id == FEET else solid_material(String(Pieces3D.about()[id].array)) if is_solid(id) else Pieces3D.leaves_of(id)
	if before:
		mi.material_override = SeeThrough.inside(Pieces3D.leaves_of(id))
		mi.layers = FrontLayer.BIT
	elif key.ends_with(" sun") or key.ends_with(" flat"):
		mi.layers = FrontLayer.BOTH
	return mi


## As the loose things of a street, but it opens round the hero who stands behind it.
static func solid_material(array: String) -> ShaderMaterial:
	return PieceLayer.skin(array)


## (A bush's dark is that of its foot; a second drawing for the sun doubles its cost. Flowers never throw one.)
static func _casts(key: String) -> GeometryInstance3D.ShadowCastingSetting:
	if key.ends_with(" sun") or key.ends_with(" flat"):
		return GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	if is_solid(key):
		return GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	return GeometryInstance3D.SHADOW_CASTING_SETTING_ON if key.contains("bush") and Quality3D.step >= PieceLayer.SUN_ON_BUSHES else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## How many of 16 points strewn over a tree's crown are in the picture and not behind the crown of a tree that stands before it. Which are
## behind one never changes while the same chunks are there.
func _open_points(tree: Array, chunk: Vector2i, frame: Rect2) -> int:
	var known := 0
	for i in 4:
		known |= int(_chunks.has(chunk + Vector2i(i & 1, i >> 1))) << i
	var own := _crown(tree)
	while tree.size() < 9:
		tree.append(-1)
	if tree[7] != known:
		tree[7] = known
		tree[8] = 0
		var at: Vector3 = tree[1]
		for i in 4:
			for other: Array in _trees.get(chunk + Vector2i(i & 1, i >> 1), []):
				var by: Vector3 = other[1]
				if by.x + by.z < at.x + at.z + 0.5 or _is_gone(other):
					continue
				var c := _crown(other)
				if absf(c.position.x - own.position.x) > c.size.x + own.size.x or absf(c.position.y - own.position.y) > c.size.y + own.size.y:
					continue
				for k in 16:
					if ((_point(own, k) - c.position) / c.size).length_squared() < 1.0:
						tree[8] |= 1 << k
	var n := 0
	var middle := frame.get_center()
	for k in 16:
		var p := _point(own, k)
		n += int(frame.has_point(p) and (not (tree[8] >> k & 1) or p.distance_squared_to(middle) < CLEAR * CLEAR))
	return n


static func _point(crown: Rect2, k: int) -> Vector2:
	return crown.position + crown.size * 1.2 * Vector2((k & 3) / 1.5 - 1.0, (k >> 2) / 1.5 - 1.0)


func _crown(tree: Array) -> Rect2:
	var foot := ScreenSieve.on_screen((tree[1] as Vector3) + Vector3(_home.x * 16 + 0.5, 0.0, _home.y * 16 + 0.5))
	var tall := float(tree[3]) * 0.866
	return Rect2(foot + Vector2(0.0, tall * 0.62), Vector2(float(tree[2]) * 0.72, tall * 0.33))


## The crowns of a chunk as the camera sees them: [middle, half how wide and high] on the screen (ScreenSieve, of the world's cells). A little
## smaller than they are: what lies behind these is hidden but for the gaps between the leaves.
func crowns(chunk: Vector2i) -> Array[Rect2]:
	var out: Array[Rect2] = []
	for tree: Array in _trees.get(chunk, []):
		if not _is_gone(tree):
			out.append(_crown(tree))
	return out


## Which squares of a chunk lie wholly behind crowns; reckoned again only when a chunk of trees before it came or went, for one chunk at a time (`now`): the
## others come with the next look. True when it was reckoned.
func _look_behind(chunk: Vector2i, now: bool) -> bool:
	var known := 0
	for i in 4:
		known |= int(_chunks.has(chunk + Vector2i(i & 1, i >> 1))) << i
	if _behind.get(chunk, -1) == known:
		return false
	if not now:
		_dirty = true
		return false
	_behind[chunk] = known
	var all: Array[Rect2] = []
	for i in 4:
		all.append_array(crowns(chunk + Vector2i(i & 1, i >> 1)))
	for tile: Array in _chunks[chunk].values():
		var f: Rect2 = tile[2]
		tile[4] = int(not all.is_empty() and CORNERS.all(func(q: Vector2) -> bool:
			var p := f.position + f.size * q
			return all.any(func(c: Rect2) -> bool: return ((p - c.position) / c.size).length_squared() < 1.0)))
	return true


## What a chunk grows, for the tests: how many of the pieces that begin so.
func count(chunk: Vector2i, begins: String) -> int:
	var n := 0
	for tile: Array in _chunks.get(chunk, {}).values():
		for id: String in tile[0]:
			if id.begins_with(begins):
				n += (tile[0][id] as PackedFloat32Array).size() / 12
	for tree: Array in _trees.get(chunk, []):
		n += int(String(tree[0]).begins_with(begins))
	return n


func has(chunk: Vector2i) -> bool:
	return _chunks.has(chunk)


func chunks() -> Array:
	return _chunks.keys()
