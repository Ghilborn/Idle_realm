class_name Plants3D
extends Node3D
## All that grows in the running game, drawn with one MultiMesh for each kind and mesh, whatever number of chunks it stands in
## (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4). Each chunk's plants lie packed by squares of TILE cells; when the camera has moved a
## little, look() puts together the squares and the trees that it sees. The trees nearest to the hero have their fine mesh, as many as the
## quality step allows (things.json, "near"); all throw the shadow of the middle one (or of their far card), also from
## outside the picture.

const TILE := 1  # cells
const MOVE := 0.5  # units the camera may go before it is chosen again what to draw
const AGAIN := 2.0  # seconds after which that is done anyhow: the sun goes round
const WIDE := 0.35  # how far a flower or a bush reaches over the edge of its square
const HIGH := 0.9  # and how high
const FAR_OUT := 26.0  # a chunk whose middle lies so far outside the picture shows nothing in it, no shadow either
const SPARE := 32  # room for so many more plants before a MultiMesh grows
const FEET := "Feet"
const SUN_ON_LEAVES := 4  # from this quality step on a tree's shadow is that of its leaves (the middle mesh), below it that of its flat picture (the far card)

var _chunks := {}  # chunk -> {tile -> [{id -> PackedFloat32Array}, its box in cells of the world, that on the screen, the houses that can hide it]}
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
		tiles[tile] = [tiles[tile], box, ScreenSieve.frame(box), null]
	_chunks[chunk] = tiles
	_trees[chunk] = trees
	_dirty = true


func drop(chunk: Vector2i) -> void:
	_dirty = _chunks.erase(chunk) or _dirty
	_trees.erase(chunk)


static func pack(here: Dictionary, id: String, t: Transform3D) -> void:
	if not here.has(id):
		here[id] = PackedFloat32Array()
	var b := t.basis
	here[id].append_array(PackedFloat32Array([b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z]))


static func is_tree(id: String) -> bool:
	return not (id.contains("bush") or id.contains("bed") or id == FEET)


## How many common trees one of these is as heavy as to draw (a willow: five).
static func weight(id: String) -> int:
	return maxi(1, roundi(float((Pieces3D.about()[id].lod as Array)[0]) / 6000.0)) if Pieces3D.about().has(id) else 1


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
	var lists := gather(from.affine_inverse(), _seen_size + Vector2.ONE * MOVE, sun_way, covers, covers_for)
	for key: String in _kinds:
		if not lists.has(key):
			_kinds[key].visible = false
	for key: String in lists:
		_draw_kind(key, lists[key])
	return true


## The picture as it was chosen for, on the screen (ScreenSieve), of the world's cells: [middle, half its size].
func picture() -> Array:
	var at := _seen_from.origin + Vector3(_home.x * 16 + 0.5, 0.0, _home.y * 16 + 0.5)
	return [ScreenSieve.on_screen(at), _seen_size + Vector2.ONE * MOVE]


## name of the drawn thing ("tr_oak_b 0": piece and mesh, "tr_oak_b sun" or "flat": its shadow) -> the packed places of all that is seen.
func gather(to_camera: Transform3D, half: Vector2, sun_way: Vector3, covers: Array[ScreenSieve.Cover], covers_for: int) -> Dictionary:
	var shown: Array = picture()
	var frame := Rect2(shown[0] - half, half * 2.0)
	var out := {}
	var full: Dictionary = PieceLayer.cfg().full
	var sun := sun_way.y < -0.05
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.2)  # (so far a shadow goes for each unit of height)
	var seen: Array = []
	for chunk: Vector2i in _chunks:
		var off := Vector2((chunk - _home) * 16)
		if not _in(to_camera * Vector3(off.x + 8.0, 2.0, off.y + 8.0), half, Vector2.ONE * FAR_OUT):
			continue
		for tile: Array in _chunks[chunk].values():
			if not frame.intersects(tile[2]):
				continue
			if tile[3] == null or _covers_for != covers_for:
				tile[3] = ScreenSieve.behind(tile[1], covers)
			if (tile[3] as Array).any(func(c: ScreenSieve.Cover) -> bool: return c.solid()):
				continue
			for id: String in tile[0]:
				_more(out, id if id == FEET else id + (" 0" if Quality3D.step >= int(full.get(id.left(6), 0)) else " 1"), tile[0][id])
		for tree: Array in _trees[chunk]:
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
					seen.append([Vector2(foot.x, foot.y).length_squared(), tree])
			elif not sun:
				continue
			if sun:
				var tip := to_camera * ((tree[1] as Vector3) + fall * float(tree[3]))
				if maxf(foot.x, tip.x) > -half.x - side and minf(foot.x, tip.x) < half.x + side and minf(low, tip.y - side * 0.5) < half.y and maxf(top, tip.y + side * 0.5) > -half.y:
					_more(out, String(tree[0]) + (" sun" if Quality3D.step >= SUN_ON_LEAVES else " flat"), tree[4])
	_covers_for = covers_for
	seen.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var near := int((PieceLayer.cfg().near as Array)[clampi(Quality3D.step, 0, 5)])
	for s: Array in seen:
		near -= int(s[1][5])
		_more(out, String(s[1][0]) + (" 0" if near >= 0 else " 1"), s[1][4])
	return out


static func _in(p: Vector3, half: Vector2, reach: Vector2) -> bool:
	return absf(p.x) < half.x + reach.x and absf(p.y) < half.y + reach.y


static func _more(out: Dictionary, key: String, list: PackedFloat32Array) -> void:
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
	var id := key.get_slice(" ", 0)
	var mi := MultiMeshInstance3D.new()
	mi.name = key
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = PieceLayer.flat() if id == FEET else Pieces3D.mesh_of(id, 0 if key.ends_with(" 0") else 2 if key.ends_with(" flat") else 1)
	mi.multimesh = mm
	mi.material_override = PieceLayer.spot() if id == FEET else Pieces3D.leaf_material()
	return mi


## (A bush's dark is that of its foot; a second drawing for the sun doubles its cost. Flowers never throw one.)
static func _casts(key: String) -> GeometryInstance3D.ShadowCastingSetting:
	if key.ends_with(" sun") or key.ends_with(" flat"):
		return GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return GeometryInstance3D.SHADOW_CASTING_SETTING_ON if key.contains("bush") and Quality3D.step >= PieceLayer.SUN_ON_BUSHES else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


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
