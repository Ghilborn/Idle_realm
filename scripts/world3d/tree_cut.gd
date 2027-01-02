class_name TreeCut
extends RefCounted
## Cuts the mesh of a tree (trees_town.py) through its trunk: the stump that stays and the tree that falls, each with a face of fresh wood (layer RINGS of
## leaf.gdshader, FELLED). So bark, roots and place are those of the tree that stood there. Plain arithmetic, for a worker thread.

const WOOD := [53, 57, 58, 59]  # the layers of bark (leaf.gdshader)
const RINGS := 51
const PETAL := 54  # a colour of its own: the chips round the stump
const ROUND := 24  # corners of the cut face
const STEPS: Array[float] = [0.0, 0.45, 0.82, 1.0]  # and its rings of triangles
const CHIPS := 16

const V := Mesh.ARRAY_VERTEX
const N := Mesh.ARRAY_NORMAL
const T := Mesh.ARRAY_TANGENT
const C := Mesh.ARRAY_COLOR
const U := Mesh.ARRAY_TEX_UV
const W := Mesh.ARRAY_TEX_UV2
const I := Mesh.ARRAY_INDEX


## How high a trunk so thick is cut.
static func height(trunk: float) -> float:
	return clampf(0.20 + trunk * 0.42, 0.24, 0.40)


static func _layer(c: Color) -> int:
	return floori(c.a * 64.0)


## `a`: the arrays of the tree's mesh. `whole`: all of it is cut, it has no layers of bark (palms, what is not made by trees_town.py). `apart`: the cut faces and the
## chips are meshes of their own (caps, top_caps), for leaf.gdshader. `unit`: how long a unit of the world is in this mesh. `flesh`: no wood, but so coloured. Back: {stump, top: arrays; wide: how thick it is there; middle: where the trunk is there (x, z)}.
static func cut(a: Array, high: float, thick: float, whole := false, apart := false, unit := 1.0, flesh := Color(0, 0, 0, 0)) -> Dictionary:
	var at: PackedVector3Array = a[V]
	var idx: PackedInt32Array = a[I] if a[I] != null else PackedInt32Array(range(at.size()))
	var tone: PackedColorArray = a[C] if a[C] != null else PackedColorArray()
	var top := _copy(a)
	var top_idx := PackedInt32Array()
	var stump := _empty(a)
	var moved := {}  # corner of the tree -> corner of the stump
	var rim: Array[PackedVector2Array] = []
	for i in range(0, idx.size(), 3):
		var three := idx.slice(i, i + 3)
		var wood := whole or _layer(tone[three[0]]) in WOOD
		var under := 0
		for k in three:
			under += int(at[k].y < high)
		if under == 0 or under == 3 or not wood:
			if under < (3 if wood else 1):
				top_idx.append_array(three)
			elif wood:  # (the tufts of grass at the foot of the finest mesh are left out: the others have none, they would spring up)
				for k in three:
					if not moved.has(k):
						moved[k] = _add(stump, a, k)
					stump[I].append(moved[k])
			continue
		var line := PackedVector2Array()
		for side in 2:  # 0 = what stays, 1 = what falls
			var face: Array[int] = []
			var to: Array = top if side else stump
			for e in 3:
				var p := three[e]
				var q := three[(e + 1) % 3]
				if (at[p].y >= high) == (side == 1):
					face.append(_add(to, a, p))
				if (at[p].y < high) != (at[q].y < high):
					var k := _between(to, a, p, q, (high - at[p].y) / (at[q].y - at[p].y))
					face.append(k)
					if side == 0:
						line.append(Vector2(to[V][k].x, to[V][k].z))
			for e in range(1, face.size() - 1):
				for k: int in [face[0], face[e], face[e + 1]]:
					if side:
						top_idx.append(k)
					else:
						stump[I].append(k)
		if line.size() == 2:
			rim.append(line)
	var middle := Vector2.ZERO
	for l in rim:
		middle += (l[0] + l[1]) * 0.5 / rim.size()
	var far := _outline(rim, middle, thick)
	var wide := 0.0
	for r in far:
		wide += r / far.size()
	top[I] = top_idx
	var out := {"stump": stump, "top": top, "wide": wide, "middle": middle, "high": high}
	if apart:
		out.caps = _blank()
		out.top_caps = _blank()
	_face(out.caps if apart else stump, middle, far, high, 1.0, flesh)
	_face(out.top_caps if apart else top, middle, far, high, -1.0, flesh)
	_chips(out.caps if apart else stump, middle, wide, unit, flesh)
	return out


## Empty arrays as leaf.gdshader wants them.
static func _blank() -> Array:
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[V] = PackedVector3Array()
	out[N] = PackedVector3Array()
	out[C] = PackedColorArray()
	out[U] = PackedVector2Array()
	out[W] = PackedVector2Array()
	out[I] = PackedInt32Array()
	return out


static func _copy(a: Array) -> Array:
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	for k: int in [V, N, T, C, U, W]:
		out[k] = a[k].duplicate() if a[k] != null else null
	out[I] = PackedInt32Array()
	return out


static func _empty(a: Array) -> Array:
	var out := _copy(a)
	for k: int in [V, N, T, C, U, W]:
		if out[k] != null:
			out[k].clear()
	return out


static func _add(to: Array, a: Array, k: int) -> int:
	to[V].append(a[V][k])
	to[N].append(a[N][k])
	for l: int in [C, U, W]:
		if to[l] != null:
			to[l].append(a[l][k])
	if to[T] != null:
		to[T].append_array(a[T].slice(k * 4, k * 4 + 4))
	return to[V].size() - 1


static func _between(to: Array, a: Array, p: int, q: int, t: float) -> int:
	to[V].append(a[V][p].lerp(a[V][q], t))
	to[N].append((a[N][p] as Vector3).lerp(a[N][q], t).normalized())
	if to[C] != null:
		to[C].append(Color((a[C][p] as Color).lerp(a[C][q], t), a[C][p].a))
	for l: int in [U, W]:
		if to[l] != null:
			to[l].append(a[l][p].lerp(a[l][q], t))
	if to[T] != null:
		to[T].append_array(a[T].slice(p * 4, p * 4 + 4))
	return to[V].size() - 1


## How far the trunk reaches from its middle, in each of ROUND directions.
static func _outline(rim: Array[PackedVector2Array], middle: Vector2, thick: float) -> PackedFloat32Array:
	var far := PackedFloat32Array()
	for i in ROUND:
		var way := Vector2.from_angle(TAU * i / ROUND)
		var best := 0.0
		for l in rim:
			var hit: Variant = Geometry2D.segment_intersects_segment(middle, middle + way * thick * 4.0, l[0], l[1])
			if hit != null:
				best = maxf(best, middle.distance_to(hit))
		far.append(best)
	for i in ROUND:  # (a gap in the trunk: as its neighbours)
		if far[i] == 0.0:
			far[i] = maxf(maxf(far[i - 1], far[(i + 1) % ROUND]), thick * 0.8)
	return far


static func _corner(to: Array, p: Vector3, n: Vector3, tone: Color, uv: Vector2) -> int:
	to[V].append(p)
	to[N].append(n)
	to[C].append(tone)
	to[U].append(uv)
	to[W].append(Vector2.ZERO)
	if to[T] != null:
		to[T].append_array(PackedFloat32Array([1, 0, 0, 1]))
	return to[V].size() - 1


static func _face(to: Array, middle: Vector2, far: PackedFloat32Array, high: float, up: float, flesh: Color) -> void:
	var rows: Array = []
	for s in STEPS.size():
		var row: Array[int] = []
		var tone := Color(1, 1, 1, (RINGS + 0.5) / 64.0) if flesh.a == 0.0 else Color(flesh * [0.62, 1.0, 0.88, 0.40][s], (PETAL + 0.5) / 64.0)
		for i in (1 if s == 0 else ROUND):
			var way := Vector2.from_angle(TAU * i / ROUND) * STEPS[s]
			var p := middle + way * far[i]
			var lift := 0.0 if s == STEPS.size() - 1 else 0.05 * far[i] * (1.0 if s == 2 else 0.4)
			row.append(_corner(to, Vector3(p.x, high + lift * up, p.y), Vector3(way.x * 0.25, up, way.y * 0.25).normalized(), tone, way))
		rows.append(row)
	for s in range(1, STEPS.size()):
		for i in ROUND:
			var j := (i + 1) % ROUND
			var o: Array = rows[s - 1]
			var q: Array = rows[s]
			if s == 1:
				to[I].append_array(PackedInt32Array([o[0], q[i], q[j]]))
			else:
				to[I].append_array(PackedInt32Array([o[i], q[i], q[j], o[i], q[j], o[j]]))


## What the axe threw out, round the foot.
static func _chips(to: Array, middle: Vector2, wide: float, unit: float, flesh: Color) -> void:
	for i in CHIPS:
		var p := middle + Vector2.from_angle(_dice(i, 0, "chip") * TAU) * (wide * 1.7 + (0.10 + 0.55 * _dice(i, 1, "chip")) * unit)
		var long := Vector2.from_angle(_dice(i, 2, "chip") * TAU) * (0.035 + 0.045 * _dice(i, 3, "chip")) * unit
		var side := long.orthogonal() * (0.45 + 0.3 * _dice(i, 4, "chip"))
		var pale := Color(0.60, 0.40, 0.20).lerp(Color(0.76, 0.56, 0.33), _dice(i, 5, "chip"))
		if flesh.a > 0.0:
			pale = flesh * (0.65 + 0.4 * _dice(i, 5, "chip"))
		pale.a = (PETAL + 0.5) / 64.0
		var k: Array[int] = []
		for q: Vector3 in [Vector3(-long.x - side.x, 0.010, -long.y - side.y), Vector3(long.x - side.x * 0.5, 0.022, long.y - side.y * 0.5), Vector3(long.x + side.x * 0.5, 0.040, long.y + side.y * 0.5), Vector3(-long.x + side.x, 0.020, -long.y + side.y)]:
			k.append(_corner(to, Vector3(q.x, q.y * unit, q.z) + Vector3(p.x, 0.0, p.y), Vector3(_dice(i, 6, "chip") - 0.5, 1.2, _dice(i, 7, "chip") - 0.5).normalized(), pale, Vector2.ZERO))
		to[I].append_array(PackedInt32Array([k[0], k[1], k[2], k[0], k[2], k[3]]))


static func _dice(i: int, k: int, what: String) -> float:
	return float(posmod(hash([i, k, what]), 997)) / 997.0


## The strip of splinters where the trunk broke off its stump: as wide as 1 to both sides along x, leaning to +z, the way it fell.
static func splinters() -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[V] = PackedVector3Array()
	a[N] = PackedVector3Array()
	a[C] = PackedColorArray()
	a[U] = PackedVector2Array()
	a[W] = PackedVector2Array()
	a[I] = PackedInt32Array()
	for i in 13:
		var x := lerpf(-0.86, 0.86, i / 12.0)
		var tall: float = (0.20 + 0.62 * _dice(i, 0, "splinter")) * sqrt(maxf(1.0 - x * x * 0.8, 0.0))
		var w := 0.055 + 0.05 * _dice(i, 1, "splinter")
		var z := 0.30 + 0.12 * (_dice(i, 2, "splinter") - 0.5)
		var tip := Vector3(x + 0.10 * (_dice(i, 3, "splinter") - 0.5), tall, z + tall * (0.25 + 0.3 * _dice(i, 4, "splinter")))
		var pale := Color(0.66, 0.45, 0.24).lerp(Color(0.82, 0.62, 0.38), _dice(i, 5, "splinter"))
		pale.a = (PETAL + 0.5) / 64.0
		var foot: Array[Vector3] = [Vector3(x - w, -0.03, z), Vector3(x + w, -0.03, z), Vector3(x, -0.03, z + w * 1.2)]
		for e in 3:
			var p := foot[e]
			var q := foot[(e + 1) % 3]
			var n := (q - p).cross(tip - p).normalized()
			if n.dot((p + q) * 0.5 - Vector3(x, 0.0, z + w * 0.4)) < 0.0:
				n = -n
			var dark := pale.darkened(0.35)
			dark.a = pale.a
			var k := _corner(a, p, n, dark, Vector2.ZERO)
			_corner(a, q, n, dark, Vector2.ZERO)
			_corner(a, tip, n, pale, Vector2.ZERO)
			a[I].append_array(PackedInt32Array([k, k + 1, k + 2]))
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


static func mesh(a: Array, caps: Array = []) -> ArrayMesh:
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	if not caps.is_empty():
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, caps)
	return m
