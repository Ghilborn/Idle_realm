class_name ShadowKeeper
extends RefCounted
## What throws a live shadow is drawn a second time for the sun, also when that shadow falls outside the picture: the box that the sun's
## map covers reaches far behind it. So whatever stands still and throws one is asked now and then where its shadow falls, and left out
## while nobody can see it (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4).

const ROUND := 20  # frames until each has been asked once
const MARGIN := 2.0  # units outside the picture: the hero walks on until it is asked again

var _all: Array = []  # [MeshInstance3D, how it throws its shadow, its outermost corners or none]
var _next := 0


## `mi` stands as it will stay. One that only throws a shadow is hidden, another throws none for that time. `corners` (outermost()): it is
## asked by these instead of by its box, whose empty corners throw shadows that nobody ever sees.
func add(mi: MeshInstance3D, corners := PackedVector3Array()) -> void:
	_all.append([mi, mi.cast_shadow, corners])


func step(cam: Camera3D, wide: float, sun_way: Vector3) -> void:
	if _all.is_empty() or not cam.is_inside_tree():
		return
	var to_camera := cam.global_transform.affine_inverse()
	var half := Vector2(cam.size * 0.5 * wide, cam.size * 0.5) + Vector2.ONE * MARGIN
	for _n in ceili(_all.size() / float(ROUND)):
		if _all.is_empty():
			return
		_next = _next % _all.size()
		var one: Array = _all[_next]
		if not is_instance_valid(one[0]):
			_all[_next] = _all[-1]
			_all.pop_back()
			continue
		_next += 1
		var mi: MeshInstance3D = one[0]
		if mi.mesh == null or not mi.is_inside_tree():
			continue
		var on := sun_way.y >= 0.0
		if not on and (one[2] as PackedVector3Array).is_empty():
			on = falls_in(to_camera, half, mi.global_transform * mi.get_aabb(), sun_way)
		elif not on:
			on = touches(to_camera, half, mi.global_transform * (one[2] as PackedVector3Array), sun_way)
		if one[1] == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			mi.layers = FrontLayer.BOTH if on else 0
		else:
			mi.cast_shadow = one[1] if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Does the shadow of what fills `box`, anywhere between it and the ground at its foot, touch the picture?
static func falls_in(to_camera: Transform3D, half: Vector2, box: AABB, sun_way: Vector3) -> bool:
	var all := PackedVector3Array()
	for i in 8:
		all.append(box.get_endpoint(i))
	return touches(to_camera, half, all, sun_way)


## The same for what lies between these corners; the lowest one is its foot.
static func touches(to_camera: Transform3D, half: Vector2, corners: PackedVector3Array, sun_way: Vector3) -> bool:
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.15)
	var foot := INF
	for p in corners:
		foot = minf(foot, p.y)
	var low := Vector2.INF
	var high := -Vector2.INF
	for p in corners:
		for q: Vector3 in [p, Vector3(p.x, foot, p.z) + fall * (p.y - foot)]:
			var s := to_camera * q
			low = low.min(Vector2(s.x, s.y))
			high = high.max(Vector2(s.x, s.y))
	return low.x < half.x and high.x > -half.x and low.y < half.y and high.y > -half.y


## The corners of a mesh that lie furthest out, one for each of 26 directions: what lies between them holds nearly all of it.
static func outermost(all: PackedVector3Array) -> PackedVector3Array:
	var ways := PackedVector3Array()
	for x in range(-1, 2):
		for y in range(-1, 2):
			for z in range(-1, 2):
				if x != 0 or y != 0 or z != 0:
					ways.append(Vector3(x, y, z))
	var far := PackedFloat32Array()
	far.resize(ways.size())
	far.fill(-INF)
	var out := PackedVector3Array()
	out.resize(ways.size())
	for p in all:
		for i in ways.size():
			var d := p.dot(ways[i])
			if d > far[i]:
				far[i] = d
				out[i] = p
	return out if not all.is_empty() else PackedVector3Array()
