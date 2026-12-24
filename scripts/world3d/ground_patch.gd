class_name GroundPatch
extends RefCounted
## A flat piece of ground for the lab: grass with worn earth, and a cobbled road in front of a building. The real ground comes in
## stage 2 (S2-01).

const LIB := "res://assets/world3d/library/library.json"


## `rect`: cells in units; `hole`: the building's rect, left out; `road`: Callable(x, z) -> 0 to 1, how much a place is road.
static func make(rect: Rect2, hole: Rect2, road: Callable, seed_: int) -> MeshInstance3D:
	var lib: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LIB))
	var noise := FastNoiseLite.new()
	noise.seed = seed_
	noise.frequency = 0.09
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	st.set_tangent(Plane(Vector3.RIGHT, 1.0))
	const STEP := 0.5
	var nx := int(rect.size.x / STEP)
	var nz := int(rect.size.y / STEP)
	for j in nz:
		for i in nx:
			var x := rect.position.x + i * STEP
			var z := rect.position.y + j * STEP
			if hole.has_point(Vector2(x + STEP / 2, z + STEP / 2)):
				continue
			var ragged := noise.get_noise_2d(x * 9.0, z * 9.0) * 0.25
			var on: float = road.call(x + STEP / 2, z + STEP / 2) + ragged
			var n := noise.get_noise_2d(x, z) + ragged
			var kind := "cobbles" if on > 0.5 else ("dirt" if on > 0.12 or n > 0.42 else ("turf" if n > -0.18 else "grass"))
			var about: Dictionary = lib[kind]
			var tone: Vector3 = {"cobbles": Vector3(0.62, 0.57, 0.52), "dirt": Vector3(0.44, 0.42, 0.38), "turf": Vector3(0.56, 0.50, 0.42), "grass": Vector3(0.44, 0.42, 0.36)}[kind]
			var corner := func(a: int, b: int) -> void:
				var px := x + a * STEP
				var pz := z + b * STEP
				px += noise.get_noise_2d(px * 23.0, pz * 23.0 + 40.0) * 0.75 * STEP  # no straight steps where two kinds meet
				pz += noise.get_noise_2d(px * 21.0 + 70.0, pz * 21.0) * 0.75 * STEP
				var v := 1.0 + noise.get_noise_2d(px * 2.7 + 90.0, pz * 2.7) * 0.35
				st.set_color(Color(tone.x * v, tone.y * v, tone.z * v, (float(about.layer) + 0.5) / 64.0))
				st.set_uv(Vector2(px, pz) / float(about.span))
				st.add_vertex(Vector3(px, 0.0, pz))
			for c: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
				corner.call(c[0], c[1])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var m := SetLibrary.set_material()
	m.set_shader_parameter("stored", false)
	mi.material_override = m
	mi.position.y = -0.1
	return mi
