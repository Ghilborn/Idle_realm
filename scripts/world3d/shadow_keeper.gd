class_name ShadowKeeper
extends RefCounted
## What throws a live shadow is drawn a second time for the sun, also when that shadow falls outside the picture: the box that the sun's
## map covers reaches far behind it. So whatever stands still and throws one is asked now and then where its shadow falls, and left out
## while nobody can see it (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4).

const ROUND := 20  # frames until each has been asked once
const MARGIN := 2.0  # units outside the picture: the hero walks on until it is asked again
const AHEAD := 3.0  # units he walks at most until all have been asked again: so much sooner a thing counts as one of FrontLayer's

var _all: Array = []  # [MeshInstance3D, how it throws its shadow, its outermost corners or none]
var _next := 0
var _front: Array[AABB] = []
var _front_sun := Vector3.ZERO
var _there: Array = []  # seen_by_sun of each of them


## `mi` stands as it will stay. One that only throws a shadow is hidden, another throws none for that time. `corners` (outermost()): it is
## asked by these instead of by its box, whose empty corners throw shadows that nobody ever sees.
func add(mi: MeshInstance3D, corners := PackedVector3Array()) -> void:
	_all.append([mi, mi.cast_shadow, corners])


## `front`: where FrontLayer's things stand. Its picture has a shadow map of its own, so whatever throws a shadow is drawn once more
## for it: only what does fall on those few trees is (S3-33: a quarter of all triangles in a garden street).
func step(cam: Camera3D, wide: float, sun_way: Vector3, front: Array[AABB] = []) -> void:
	if _all.is_empty() or not cam.is_inside_tree():
		return
	if front != _front or not sun_way.is_equal_approx(_front_sun):
		_front = front.duplicate()
		_front_sun = sun_way
		_there = front.map(func(b: AABB) -> Array: return seen_by_sun(box_corners(b), sun_way))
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
		var before := not _there.is_empty()
		if not on:
			var corners := box_corners(mi.global_transform * mi.get_aabb()) if (one[2] as PackedVector3Array).is_empty() else mi.global_transform * (one[2] as PackedVector3Array)
			var fall := reach(to_camera, corners, sun_way)
			on = meet(fall, Rect2(-half, half * 2.0))
			if before:
				var own := seen_by_sun(corners, sun_way)
				before = _there.any(func(o: Array) -> bool: return shades(own, o))
		if one[1] == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			mi.layers = (FrontLayer.BOTH if before else 1) if on else 0
		else:
			mi.cast_shadow = one[1] if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Does the shadow of what fills `box`, anywhere between it and the ground at its foot, touch the picture?
static func falls_in(to_camera: Transform3D, half: Vector2, box: AABB, sun_way: Vector3) -> bool:
	return touches(to_camera, half, box_corners(box), sun_way)


## The same for what lies between these corners; the lowest one is its foot.
static func touches(to_camera: Transform3D, half: Vector2, corners: PackedVector3Array, sun_way: Vector3) -> bool:
	return meet(reach(to_camera, corners, sun_way), Rect2(-half, half * 2.0))


## Have these places (reach) anything in common with the area?
static func meet(places: PackedVector2Array, area: Rect2) -> bool:
	var box := Rect2(places[0], Vector2.ZERO)
	for p in places:
		if area.has_point(p):
			return true
		box = box.expand(p)
	if not box.intersects(area):
		return false
	return not Geometry2D.intersect_polygons(Geometry2D.convex_hull(places), PackedVector2Array([area.position, Vector2(area.end.x, area.position.y), area.end, Vector2(area.position.x, area.end.y)])).is_empty()


## How these corners lie in the sun's own view: [their outline, how near to it they begin, how far they reach, the box round the outline]. What a thing shades
## lies within its outline there, behind it.
static func seen_by_sun(corners: PackedVector3Array, sun_way: Vector3) -> Array:
	var side := sun_way.cross(Vector3.UP if absf(sun_way.y) < 0.99 else Vector3.RIGHT).normalized()
	var up := side.cross(sun_way).normalized()
	var flat := PackedVector2Array()
	var near := INF
	var far := -INF
	for p in corners:
		flat.append(Vector2(p.dot(side), p.dot(up)))
		near = minf(near, p.dot(sun_way))
		far = maxf(far, p.dot(sun_way))
	var box := Rect2(flat[0], Vector2.ZERO)
	for q in flat:
		box = box.expand(q)
	return [Geometry2D.convex_hull(flat), near, far, box]


## Does the shadow of the first fall on the second (both from seen_by_sun)?
static func shades(own: Array, other: Array) -> bool:
	return own[1] < other[2] and (own[3] as Rect2).intersects(other[3]) and not Geometry2D.intersect_polygons(own[0], other[0]).is_empty()


static func box_corners(box: AABB) -> PackedVector3Array:
	var all := PackedVector3Array()
	for i in 8:
		all.append(box.get_endpoint(i))
	return all


## Where on the picture, from its middle, these corners and their shadows lie.
static func reach(to_camera: Transform3D, corners: PackedVector3Array, sun_way: Vector3) -> PackedVector2Array:
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.15)
	var foot := INF
	for p in corners:
		foot = minf(foot, p.y)
	var out := PackedVector2Array()
	for p in corners:
		for q: Vector3 in [p, Vector3(p.x, foot, p.z) + fall * (p.y - foot)]:
			var s := to_camera * q
			out.append(Vector2(s.x, s.y))
	return out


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
