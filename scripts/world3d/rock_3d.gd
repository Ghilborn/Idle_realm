class_name Rock3D
extends RefCounted
## Rocks and the blocks of ledges: a ball cut by flat faces, its edges a little worn, moss where it lies level.

## `block`: upright sides, for the blocks of a ledge.
static func mesh(size: Vector3, dice: int, moss := 0.5, faces := 13, block := false, round_ := 28) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = dice
	var cuts: Array[Plane] = []
	for i in faces:
		var n := Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.7, 1.0), rng.randf_range(-1, 1)).normalized()
		cuts.append(Plane(n, rng.randf_range(0.62, 0.92)))
	if block:
		cuts.resize(4)
		for i in 7:
			var a := TAU * (i + rng.randf_range(-0.38, 0.38)) / 7.0
			cuts.append(Plane(Vector3(cos(a), rng.randf_range(-0.04, 0.42), sin(a)).normalized(), rng.randf_range(0.62, 0.92)))
		cuts.append(Plane(Vector3(rng.randf_range(-0.6, 0.6), 1.0, rng.randf_range(-0.6, 0.6)).normalized(), rng.randf_range(0.62, 0.78)))
		cuts.append(Plane(Vector3.DOWN, 1.0))
	cuts.append(Plane(Vector3(rng.randf_range(-0.12, 0.12), 1.0, rng.randf_range(-0.12, 0.12)).normalized(), rng.randf_range(0.55, 0.75)))
	var ball := SphereMesh.new()
	ball.radial_segments = round_
	ball.rings = round_ * 4 / 7
	var arrays := ball.get_mesh_arrays()
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bumps := FastNoiseLite.new()
	bumps.seed = dice
	bumps.frequency = 1.6
	for i in at.size():
		var d := at[i].normalized()
		var r := 0.0
		for c in cuts:  # (a soft least of all the faces: worn edges)
			r += exp(-26.0 * minf(c.d / maxf(c.normal.dot(d), 0.02), 3.0))
		r = -log(r) / 26.0
		if block:  # beds of harder and softer stone, cracks, chips
			var y := d.y * r
			var beds := sin(y * 15.0 + bumps.get_noise_3dv(d * 0.9) * 5.0)
			r += (smoothstep(-0.2, 0.3, beds) - 0.5) * 0.055 * (1.0 - absf(d.y))
			r -= 0.10 * maxf(0.0, 1.0 - absf(bumps.get_noise_3dv(Vector3(d.x, d.y * 0.35, d.z) * 2.6)) * 9.0) * (1.0 - absf(d.y))
			r += bumps.get_noise_3dv(d * 6.0) * 0.05
		at[i] = d * (r + bumps.get_noise_3dv(d * 2.0) * 0.045) * size
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var smooth_: Array[Vector3] = []
	smooth_.resize(at.size())
	for i in range(0, idx.size(), 3):
		var n := (at[idx[i + 2]] - at[idx[i]]).cross(at[idx[i + 1]] - at[idx[i]])
		for k in 3:
			smooth_[idx[i + k]] += n
	var tone := rng.randf_range(0.80, 1.05)
	for i in range(0, idx.size(), 3):
		var flat := (at[idx[i + 2]] - at[idx[i]]).cross(at[idx[i + 1]] - at[idx[i]]).normalized()
		for k in 3:
			var p := at[idx[i + k]]
			var n := (smooth_[idx[i + k]].normalized() * 0.55 + flat * 0.45).normalized()
			var green := smoothstep(0.50, 0.95, n.y + bumps.get_noise_3dv(p * 3.2) * 0.75 - 0.10) * moss
			var layers := 0.88 + 0.12 * sin(p.y * 9.0 + bumps.get_noise_3dv(p * 0.8) * 7.0)  # the bands it was laid down in
			var foot := lerpf(0.45, 1.0, smoothstep(-0.5, 0.35, p.y / size.y))
			var c := Color(0.70, 0.75, 0.82).lerp(Color(0.34, 0.46, 0.19), green) * tone * foot * layers
			c.a = (24.0 + 0.5) / 64.0  # (the outside's rough stone, that has no joints: SetLibrary.outside)
			st.set_color(c)
			st.set_normal(n)
			var q := flat.abs()
			st.set_uv((Vector2(p.z, p.y) if q.x > q.y and q.x > q.z else (Vector2(p.x, p.z) if q.y > q.z else Vector2(p.x, p.y))) * 0.6)
			st.add_vertex(p)
	return st.commit()
