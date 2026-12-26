class_name Plants3D
extends Node3D
## All that grows in the running game, drawn with one MultiMesh for each kind and mesh, whatever number of chunks it stands in
## (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4). Each chunk's plants lie packed by squares of TILE cells; when the camera has moved a
## little, look() puts together the squares and the trees that it sees. The trees nearest to the hero have their fine mesh, as many as the
## quality step allows (things.json, "near"); all throw the shadow of the middle one, also from outside the picture.

const TILE := 2  # cells
const MOVE := 0.75  # units the camera may go before it is chosen again what to draw
const AGAIN := 2.0  # seconds after which that is done anyhow: the sun goes round
const LOW := Vector2(1.9, 1.5)  # how far a square with its flowers and bushes reaches from its middle, across the picture and up it
const FAR_OUT := 26.0  # a chunk whose middle lies so far outside the picture shows nothing in it, no shadow either
const SPARE := 32  # room for so many more plants before a MultiMesh grows
const FEET := "Feet"

var _chunks := {}  # chunk -> {tile -> {id -> PackedFloat32Array}}
var _trees := {}  # chunk -> [[piece, foot, how far its crown reaches, how high, its packed place, how many common trees it is as heavy as]]
var _kinds := {}  # name of the drawn thing -> MultiMeshInstance3D
var _home := Vector2i(1 << 30, 0)  # the chunk that this node lies on
var _seen_from := Transform3D(Basis.IDENTITY, Vector3.INF)
var _seen_size := Vector2.ZERO
var _dirty := false
var _step := -1
var _since := 0.0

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
			var tile := Vector2i(floori(t.origin.x / TILE), floori(t.origin.z / TILE))
			if not tiles.has(tile):
				tiles[tile] = {}
			var here: Dictionary = tiles[tile]
			var at := t
			at.origin += Vector3(off.x, 0.0, off.y)
			if is_tree(id):
				var alone := {}
				_pack(alone, id, at)
				var big := size_of(id) * t.basis.x.length()
				trees.append([id, at.origin, big.x, big.y, alone[id], weight(id)])
			else:
				_pack(here, id, at)
			_pack(here, FEET, Transform3D(Basis.from_scale(Vector3.ONE * float(feet.get(id, 1.0)) * t.basis.x.length()), at.origin + Vector3.UP * lift))
	_chunks[chunk] = tiles
	_trees[chunk] = trees
	_dirty = true


func drop(chunk: Vector2i) -> void:
	_dirty = _chunks.erase(chunk) or _dirty
	_trees.erase(chunk)


static func _pack(here: Dictionary, id: String, t: Transform3D) -> void:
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


## Every frame, after the camera has moved. `wide`: the picture's width for its height; `sun_way`: where the sunlight goes, zero = no live sun.
func look(cam: Camera3D, wide: float, sun_way: Vector3, delta := 0.0) -> void:
	if _home.x == 1 << 30:
		return
	position = Iso3D.place(_home * 16, 0.0)
	var from := cam.transform.translated(-position)
	var half := Vector2(cam.size * 0.5 * wide, cam.size * 0.5)
	_since += delta
	if _since < AGAIN and not _dirty and _step == Quality3D.step and from.origin.distance_squared_to(_seen_from.origin) < MOVE * MOVE and half.x <= _seen_size.x and half.y <= _seen_size.y and half.x > _seen_size.x * 0.8:
		return
	_dirty = false
	_since = 0.0
	_step = Quality3D.step
	_seen_from = from
	_seen_size = half * 1.04
	var lists := gather(from.affine_inverse(), _seen_size + Vector2.ONE * MOVE, sun_way)
	for key: String in _kinds:
		if not lists.has(key):
			_kinds[key].visible = false
	for key: String in lists:
		_draw_kind(key, lists[key])


## name of the drawn thing ("tr_oak_b 0": piece and mesh, "tr_oak_b sun": its shadow) -> the packed places of all that is seen.
func gather(to_camera: Transform3D, half: Vector2, sun_way: Vector3) -> Dictionary:
	var out := {}
	var full: Dictionary = PieceLayer.cfg().full
	var sun := sun_way.y < -0.05
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.2)  # (so far a shadow goes for each unit of height)
	var seen: Array = []
	for chunk: Vector2i in _chunks:
		var off := Vector2((chunk - _home) * 16)
		if not _in(to_camera * Vector3(off.x + 8.0, 2.0, off.y + 8.0), half, Vector2.ONE * FAR_OUT):
			continue
		for tile: Vector2i in _chunks[chunk]:
			var here: Dictionary = _chunks[chunk][tile]
			var up: float = (here[FEET] as PackedFloat32Array)[7]
			if _in(to_camera * Vector3(off.x + (tile.x + 0.5) * TILE, up, off.y + (tile.y + 0.5) * TILE), half, LOW):
				for id: String in here:
					_more(out, id if id == FEET else id + (" 0" if Quality3D.step >= int(full.get(id.left(6), 0)) else " 1"), here[id])
		for tree: Array in _trees[chunk]:
			var foot := to_camera * (tree[1] as Vector3)
			var side: float = tree[2]
			var low := foot.y - side * 0.5
			var top := foot.y + float(tree[3]) * 0.866 + side * 0.5
			if absf(foot.x) < half.x + side and low < half.y and top > -half.y:
				seen.append([Vector2(foot.x, foot.y).length_squared(), tree])
			elif not sun:
				continue
			if sun:
				var tip := to_camera * ((tree[1] as Vector3) + fall * float(tree[3]))
				if maxf(foot.x, tip.x) > -half.x - side and minf(foot.x, tip.x) < half.x + side and minf(low, tip.y - side * 0.5) < half.y and maxf(top, tip.y + side * 0.5) > -half.y:
					_more(out, String(tree[0]) + " sun", tree[4])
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
	var n := list.size() / 12
	if mm.instance_count < n or mm.instance_count > n * 2 + SPARE * 2:
		mm.instance_count = n + SPARE
	var last := list.slice(0, 12)
	for i in mm.instance_count - n:  # (the room to spare lies on the first plant: the box round all of them stays small)
		list.append_array(last)
	mm.buffer = list
	mm.visible_instance_count = n
	mi.visible = true
	mi.cast_shadow = _casts(key)


func _node(key: String) -> MultiMeshInstance3D:
	var id := key.get_slice(" ", 0)
	var mi := MultiMeshInstance3D.new()
	mi.name = key
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = PieceLayer.flat() if id == FEET else Pieces3D.mesh_of(id, 0 if key.ends_with(" 0") else 1)
	mi.multimesh = mm
	mi.material_override = PieceLayer.spot() if id == FEET else Pieces3D.leaf_material()
	return mi


## (A bush's dark is that of its foot; a second drawing for the sun doubles its cost. Flowers never throw one.)
static func _casts(key: String) -> GeometryInstance3D.ShadowCastingSetting:
	if key.ends_with(" sun"):
		return GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return GeometryInstance3D.SHADOW_CASTING_SETTING_ON if key.contains("bush") and Quality3D.step >= PieceLayer.SUN_ON_BUSHES else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## What a chunk grows, for the tests: how many of the pieces that begin so.
func count(chunk: Vector2i, begins: String) -> int:
	var n := 0
	for here: Dictionary in _chunks.get(chunk, {}).values():
		for id: String in here:
			if id.begins_with(begins):
				n += (here[id] as PackedFloat32Array).size() / 12
	for tree: Array in _trees.get(chunk, []):
		n += int(String(tree[0]).begins_with(begins))
	return n


func has(chunk: Vector2i) -> bool:
	return _chunks.has(chunk)


func chunks() -> Array:
	return _chunks.keys()
