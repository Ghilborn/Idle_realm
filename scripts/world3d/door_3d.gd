class_name Door3D
extends RefCounted
## The street door of a kit house that swings (docs/plans/world_rebuild, S2-17). The kit makes a door's piece of wall twice, with its leaf
## shut and with its leaf open. of() takes the leaf out of the two: the corners that differ, and the hinge and the angle that lead from one
## to the other. So the art needs no third file, and any new door made the same way swings by itself. A finished set has its leaf as a
## part of its own (SetNode.swing).
##
## Who opens it: the DoorState of the game's DoorNode, which goes on working undrawn (share()).

const NEAR := 0.002  # units: the same corner in both files
const FIT := 0.03  # units: how far a corner of the turned leaf may lie from where the open one has it
const SHUT := 0.15  # what is left of a door's light on the street when it is shut: the gap under it
const LETS_LIGHT := 0.1  # so far open, the wall of the light grid has its gap

static var _kept := {}
static var _lock := Mutex.new()


static var _all_open := OS.get_cmdline_user_args().has("--doors=open")  # developer option, for pictures

## {wall, leaf (models like KitHouse.read_model's), hinge (in the piece), angle (radians, into the house), made (the angle between the two
## files)}, or {} when the two do not fit together. The street lies at +z of the piece.
static func of(names: String, shut: Dictionary, wide: Dictionary) -> Dictionary:
	_lock.lock()
	var there: Variant = _kept.get(names)
	_lock.unlock()
	if there is Dictionary and there.get("md5") == [shut.get("md5"), wide.get("md5")]:
		return there.door
	var door := _split(shut, wide)
	_lock.lock()
	_kept[names] = {"md5": [shut.get("md5"), wide.get("md5")], "door": door}
	_lock.unlock()
	return door


static func _split(shut: Dictionary, wide: Dictionary) -> Dictionary:
	var ai: PackedInt32Array = shut.arrays[Mesh.ARRAY_INDEX]
	var mine := _loose(shut, _places(wide))
	var a := _middles(shut, mine)
	var b := _middles(wide, _loose(wide, _places(shut)))
	if a.size() < 10 or b.size() < 10:
		return {}
	# A leaf is long and thin seen from above, so its long axis shows how far it has turned; its middle shows where it went. (The files
	# need not list the triangles in the same order.) Then once more with each triangle and the one it became.
	var best := {}
	for half: float in [0.0, PI]:
		var turn := wrapf(_axis(b) - _axis(a) + half, -PI, PI)
		if absf(turn) < 0.5 or absf(turn) > 2.6:
			continue
		var move := _mean(b) - _mean(a).rotated(turn)
		for again in 3:
			var pairs := _pairs(a, b, turn, move)
			if pairs[0].size() < a.size() * 0.5:
				break
			var ma := _mean(pairs[0])
			var mb := _mean(pairs[1])
			var s := 0.0
			var c := 0.0
			for i in pairs[0].size():
				var p := Vector2(pairs[0][i].x, pairs[0][i].z) - ma
				var q := Vector2(pairs[1][i].x, pairs[1][i].z) - mb
				s += p.cross(q)
				c += p.dot(q)
			turn = atan2(s, c)
			move = mb - ma.rotated(turn)
			best = {"turn": turn, "move": move, "fits": pairs[0].size()}
	if best.is_empty() or best.fits < a.size() * 0.95:
		return {}
	# The hinge is the point that stays: h = h turned + move.
	var k: float = 1.0 / tan(best.turn * 0.5)
	var m: Vector2 = best.move
	var is_leaf := {}
	for i in mine:
		is_leaf[i] = true
	var rest := PackedInt32Array()
	for i in ai.size():
		if not is_leaf.has(i):
			rest.append(i)
	return {"wall": _part(shut, rest), "leaf": _part(shut, mine), "hinge": Vector3(_hinge_x(k, m), 0.0, (m.y + k * m.x) * 0.5),
		"made": -float(best.turn),  # (seen from above x to z turns the other way round than Basis does)
		"angle": absf(best.turn) * (1.0 if _hinge_x(k, m) < _mean(a).x else -1.0)}  # always into the house: nobody on the step is hit


static func _hinge_x(k: float, m: Vector2) -> float:
	return (m.x - k * m.y) * 0.5


static func _mean(of_: PackedVector3Array) -> Vector2:
	var sum := Vector2.ZERO
	for p in of_:
		sum += Vector2(p.x, p.z)
	return sum / of_.size()


static func _axis(of_: PackedVector3Array) -> float:
	var m := _mean(of_)
	var xx := 0.0
	var xy := 0.0
	var yy := 0.0
	for p in of_:
		var q := Vector2(p.x, p.z) - m
		xx += q.x * q.x
		xy += q.x * q.y
		yy += q.y * q.y
	return 0.5 * atan2(2.0 * xy, xx - yy)


## Each triangle of the shut leaf that the turn brings to one of the open leaf, and that one.
static func _pairs(a: PackedVector3Array, b: PackedVector3Array, turn: float, move: Vector2) -> Array[PackedVector3Array]:
	var out: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array()]
	for p in a:
		var q := Vector2(p.x, p.z).rotated(turn) + move
		var there := Vector3(q.x, p.y, q.y)
		var near := FIT
		var who := Vector3.INF
		for o in b:
			if absf(o.y - p.y) < 0.004:
				var d := o.distance_to(there)
				if d < near:
					near = d
					who = o
		if who != Vector3.INF:
			out[0].append(p)
			out[1].append(who)
	return out


## A model of some of the corners of another.
static func _part(m: Dictionary, some: PackedInt32Array) -> Dictionary:
	var old: Array = m.arrays
	var n: PackedInt32Array = old[Mesh.ARRAY_INDEX]
	var at := {}
	var from := PackedInt32Array()
	var idx := PackedInt32Array()
	for i in some:
		var k := n[i]
		if not at.has(k):
			at[k] = from.size()
			from.append(k)
		idx.append(at[k])
	var v := PackedVector3Array()
	var nor := PackedVector3Array()
	var tan_ := PackedFloat32Array()
	var col := PackedColorArray()
	var uv := PackedVector2Array()
	var run := PackedFloat32Array()
	for k in from:
		v.append(old[Mesh.ARRAY_VERTEX][k])
		nor.append(old[Mesh.ARRAY_NORMAL][k])
		tan_.append_array((old[Mesh.ARRAY_TANGENT] as PackedFloat32Array).slice(k * 4, k * 4 + 4))
		col.append(old[Mesh.ARRAY_COLOR][k])
		uv.append(old[Mesh.ARRAY_TEX_UV][k])
		if not (m.run as PackedFloat32Array).is_empty():
			run.append(m.run[k])
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = v
	out[Mesh.ARRAY_NORMAL] = nor
	out[Mesh.ARRAY_TANGENT] = tan_
	out[Mesh.ARRAY_COLOR] = col
	out[Mesh.ARRAY_TEX_UV] = uv
	out[Mesh.ARRAY_INDEX] = idx
	var part := {"arrays": out, "run": run}
	if m.has("own"):
		part["own"] = m.own
	return part


static func _key(v: Vector3) -> Vector3i:
	return Vector3i((v / NEAR).round())


static func _middle(m: Dictionary, i: int) -> Vector3:
	var v: PackedVector3Array = m.arrays[Mesh.ARRAY_VERTEX]
	var n: PackedInt32Array = m.arrays[Mesh.ARRAY_INDEX]
	return (v[n[i]] + v[n[i + 1]] + v[n[i + 2]]) / 3.0


## Every triangle of a model by where it lies.
static func _places(m: Dictionary) -> Dictionary:
	var out := {}
	for i in range(0, (m.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size(), 3):
		out[_key(_middle(m, i))] = true
	return out


## The places in the index list of all triangles that do not lie at any of `there`.
static func _loose(m: Dictionary, there: Dictionary) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in range(0, (m.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size(), 3):
		if not there.has(_key(_middle(m, i))):
			out.append_array([i, i + 1, i + 2])
	return out


static func _middles(m: Dictionary, some: PackedInt32Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in range(0, some.size(), 3):
		out.append(_middle(m, some[i]))
	return out


## How far the street door of this building stands open, 0 to 1: the game's own DoorNode says it.
static func share(b: Dictionary) -> float:
	if _all_open:
		return 1.0
	var holder: Variant = Building._holders.get(b.rect)
	if not is_instance_valid(holder):
		return 0.0
	for d: DoorNode in (holder as Building).doors:
		if d.is_street() and d.door.cell == b.get("door"):
			return smoothstep(0.0, 1.0, d.state.open)
	return 0.0
