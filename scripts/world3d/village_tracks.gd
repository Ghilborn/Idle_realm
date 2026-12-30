class_name VillageTracks
extends RefCounted
## What wheels and hooves have left on the bare earth of a village (the owner, 28 December): ruts along every lane, that bend round the well
## in the square and leave by the next lane. One flat strip each, darkened into the ground by tracks.gdshader; the layout alone says where.

const WIDE := 2.0  # units: a strip, its two ruts and the hoof prints between them
const STEP := 0.5  # units along
const LIFT := 0.018  # over the ground, under the dark at a thing's foot (PieceLayer.LIFT)
const ROUND_WELL := Vector2(5.0, 3.6)  # cells: half the turning circle in the square, at most
const SHARE := 0.36  # of a small square

static var _stuff: ShaderMaterial
static var _of := {}  # SettlementTown -> its lines (the last few towns)
static var _lock := Mutex.new()


## The tracks inside `area` (cells) as one mesh, its corners counted from the area's corner, or null. foot: place in cells -> height of the ground.
static func lay(gen: WorldGenerator, area: Rect2i, foot: Callable) -> MeshInstance3D:
	if gen.pois == null or BuildingShape.layout_version < SettlementLayout.NEW_LOTS:
		return null
	var town: SettlementTown = null
	for c: Vector2i in [area.position, area.end - Vector2i.ONE, Vector2i(area.position.x, area.end.y - 1), Vector2i(area.end.x - 1, area.position.y), area.get_center()]:
		var p := gen.pois.poi_at(c)
		if town == null and String(p.get("type", "")) == "village" and p.get("town") is SettlementTown:
			town = p.town
	if town == null:
		return null
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var how := PackedColorArray()
	var idx := PackedInt32Array()
	var box := Rect2(area)
	for l: Dictionary in lines(town):
		var pts: PackedVector2Array = l.points
		var row := -1  # where the last row of corners stands in `at`
		for i in pts.size():
			var here := box.has_point(pts[i])
			if not here and not (i + 1 < pts.size() and box.has_point(pts[i + 1])):  # (one row before it comes in, so that the strips of two areas meet)
				row = -1
				continue
			var way := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
			var side := Vector2(-way.y, way.x)
			var fade := minf(1.0, minf(i * STEP / 2.5, (pts.size() - 1 - i) * STEP / 6.0))
			for s: float in [-0.5, 0.5]:
				var q := pts[i] + side * s * WIDE
				at.append(Vector3(q.x - box.position.x, float(foot.call(q)) + LIFT, q.y - box.position.y))
				uv.append(Vector2(s * WIDE, i * STEP + float(l.salt)))
				how.append(Color(float(l.deep) * fade, 0.5 + 0.5 * side.x, 0.5 + 0.5 * side.y))
			if row >= 0:
				idx.append_array([row, row + 1, at.size() - 2, row + 1, at.size() - 1, at.size() - 2])
			row = at.size() - 2 if here else row
			if not here:
				row = at.size() - 2
	if idx.is_empty():
		return null
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_COLOR] = how
	a[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var mi := MeshInstance3D.new()
	mi.name = "Tracks"
	mi.mesh = mesh
	mi.material_override = _skin()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _skin() -> ShaderMaterial:
	if _stuff == null:
		_stuff = ShaderMaterial.new()
		_stuff.shader = preload("res://shaders/world3d/tracks.gdshader")
		_stuff.render_priority = -1  # (before the dark at the feet)
	return _stuff


## [{points (cells of the world, STEP apart), deep, salt}]: to each lane one that turns left at the well and one that turns right, and a fainter one.
static func lines(town: SettlementTown) -> Array:
	_lock.lock()
	var known: Variant = _of.get(town)
	_lock.unlock()
	if known != null:
		return known
	var out := []
	var well := Vector2(town.plaza.get_center())
	var ring := ROUND_WELL.min(Vector2(town.plaza.size) * SHARE)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([town.layout.seed_value, "tracks"])
	for st: Dictionary in town.layout.streets:
		var path: Array = st.path
		if path.size() < 8 or String(st.get("to", "")) != "green":
			continue
		for turn: int in [1, -1, 0]:
			var pts := PackedVector2Array()
			var off := rng.randf_range(-0.55, 0.55)
			for i in range(0, path.size(), 4):
				var p := Vector2(path[i] + town.origin) + Vector2(0.5, 0.5)
				var way := (Vector2(path[mini(i + 3, path.size() - 1)]) - Vector2(path[maxi(i - 3, 0)])).normalized()
				p += Vector2(-way.y, way.x) * (off + rng.randf_range(-0.22, 0.22))
				if ((p - well) / ring).length() < 1.25:
					break
				pts.append(p)
			if pts.size() < 3:
				continue
			var from := ((pts[-1] - well) / ring).angle()
			var most := 9 if turn != 0 else 2
			for k in range(1, most):  # round the well
				var share := 1.0 + (0.10 if turn == 0 else 0.0) + rng.randf_range(-0.04, 0.04)
				pts.append(well + Vector2.from_angle(from + (turn if turn != 0 else 1) * k * 0.42) * ring * share)
			for k in 2:
				pts = _rounder(pts)
			out.append({"points": _even(pts), "deep": rng.randf_range(0.75, 1.0) if turn != 0 else 0.5, "salt": rng.randf_range(0.0, 50.0)})
	_lock.lock()
	if _of.size() > 8:
		_of.clear()
	_of[town] = out
	_lock.unlock()
	return out


static func _rounder(p: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array([p[0]])
	for i in p.size() - 1:
		out.append(p[i].lerp(p[i + 1], 0.25))
		out.append(p[i].lerp(p[i + 1], 0.75))
	out.append(p[-1])
	return out


static func _even(p: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array([p[0]])
	var left := STEP
	for i in p.size() - 1:
		var a := p[i]
		var d := a.distance_to(p[i + 1])
		while d >= left:
			a = a.move_toward(p[i + 1], left)
			d -= left
			left = STEP
			out.append(a)
		left -= d
	return out
