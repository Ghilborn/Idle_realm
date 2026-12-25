extends SceneTree
## The plain faces of library_faces.py, each on one simple block, in the game's own light and angle (S2-32).
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 900x900 --script res://tools/world3d/library_look.gd -- --in=build/world3d/faces --out=/tmp/faces SHOT ...
##   SHOT  stone:12  plaster:22  timber:12  all:12      a block (or all three beside each other) at that hour; stone:12:0.0625 with voxel blocks

const FACES := ["stone", "plaster", "timber", "timber_end", "thatch", "slate", "bark", "earth", "log", "adobe", "castle", "ground"]
const SPAN := {"stone": 2.0, "plaster": 3.0, "timber": 1.6, "timber_end": 0.5, "thatch": 2.0, "slate": 1.6, "bark": 1.5, "earth": 3.0, "log": 1.6, "adobe": 3.0, "castle": 2.0, "ground": 1.0}
const TINT := Color(1, 1, 1)
const STONE := Color(0.437, 0.440, 0.453)  # kit v3's colours on the pale faces: COLOURS in library_faces.py
const PLASTER := Color(0.737, 0.642, 0.483)
const BOARD := Color(0.579, 0.529, 0.480)
const THATCH := Color(0.300, 0.337, 0.431)
const SLATE := Color(0.093, 0.108, 0.135)
const BARK := Color(0.349, 0.362, 0.378)
const EARTH := Color(0.416, 0.460, 0.533)
const LOG := Color(0.346, 0.329, 0.37)
const ADOBE := Color(0.808, 0.801, 0.780)
const CASTLE := Color(0.410, 0.400, 0.380)
const OAK := Color(0.192, 0.193, 0.215)

var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var place: Node3D
var skin: ShaderMaterial


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var from := "build/world3d/faces"
	var out := "/tmp/faces"
	var shots: Array[String] = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="):
			from = a.trim_prefix("--in=")
		elif a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		else:
			shots.append(a)
	skin = SetLibrary.set_material("library")
	skin.set_shader_parameter("stored", false)
	for k: String in ["albedo", "nrm"]:
		var all: Array[Image] = []
		for f: String in FACES.slice(0, -1):
			var im := Image.load_from_file("%s/%s_%s.png" % [from, f, k])
			im.convert(Image.FORMAT_RGBA8)
			im.generate_mipmaps()
			all.append(im)
		var bare := Image.create(all[0].get_width(), all[0].get_height(), true, Image.FORMAT_RGBA8)  # the ground: nothing but a colour
		bare.fill(Color(0.40, 0.385, 0.36) if k == "albedo" else Color(0.5, 0.5, 0.95, 1.0))
		all.append(bare)
		var t := Texture2DArray.new()
		t.create_from_images(all)
		skin.set_shader_parameter("lib_" + k, t)
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	root.add_child(we)
	var sun := SkyClock.make_sun()
	root.add_child(sun)
	clock.sun = sun
	clock.environment = we.environment
	clock.live_sun = true
	root.add_child(grid)
	root.add_child(cam)
	Iso3D.origin = Vector2i.ZERO
	for s in shots:
		var bits := s.split(":")
		if place != null:
			place.queue_free()
		place = Node3D.new()
		root.add_child(place)
		var now := clock.at(float(bits[1]))
		clock.apply(now)
		RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[2]) if bits.size() > 2 else 0.0)
		_block(Vector3(0, -0.1, 0), Vector3(14, 0.2, 14), 0.02, ["ground", "ground", "ground"], 0, TINT)
		var high := 1.75
		var look := Vector3(0, 0.30, 0)
		match bits[0]:
			"stone":
				_stone(Vector3.ZERO)
			"plaster":
				_plaster(Vector3.ZERO)
				look.y = 0.5
				high = 2.0
			"timber":
				_timber(Vector3.ZERO)
				look = Vector3(-0.05, 0.15, 0.08)
				high = 2.0
			"thatch":  # a thick layer and the one above it
				look.y = 0.35
				high = 1.95
				for k in 2:
					_block(Vector3(0, 0.34 + 0.20 * k, 0.20 - 0.30 * k), Vector3(1.2, 0.16, 0.95), 0.05, ["thatch", "thatch", "thatch"], 0, THATCH * (1.0 - 0.06 * k)).rotation.x = 0.62
			"slate":
				look.y = 0.32
				for row in 4:
					for k in 5:
						var n := k + row * 7
						var one := _block(Vector3(-0.60 + 0.262 * k + 0.13 * (row % 2), 0.20 + 0.115 * row, 0.36 - 0.17 * row), Vector3(0.255, 0.022, 0.34), 0.005, ["slate", "slate", "slate"], 0, SLATE * (0.78 + 0.13 * ((n * 5) % 7)))
						one.rotation.x = 0.52 + 0.02 * ((n * 3) % 4)
			"bark":
				_log(Vector3(0, 0.24, 0.0), 0.23, 1.5, "bark", BARK)
				look.y = 0.22
			"log":  # a wall of them
				for k in 4:
					_log(Vector3(0.05 * (k % 2), 0.16 + 0.275 * k, 0.0), 0.16, 1.6, "log", LOG * (0.90 + 0.08 * ((k * 3) % 4)))
				look.y = 0.42
				high = 2.0
			"adobe":
				_block(Vector3(0, 0.53, 0), Vector3(1.2, 1.1, 0.34), 0.075, ["adobe", "adobe", "adobe"], 0, ADOBE)
				look.y = 0.5
				high = 2.0
			"castle":
				_block(Vector3(0, 0.22, 0), Vector3(1.15, 0.46, 0.5), 0.022, ["castle", "castle", "castle"], 5, CASTLE)
				_block(Vector3(-0.31, 0.66, 0), Vector3(0.52, 0.40, 0.48), 0.022, ["castle", "castle", "castle"], 5, CASTLE * 1.12)
				_block(Vector3(0.28, 0.66, 0.0), Vector3(0.62, 0.40, 0.48), 0.022, ["castle", "castle", "castle"], 5, CASTLE * 0.88)
				look.y = 0.42
				high = 2.0
			"earth":
				_block(Vector3(0, 0.03, 0), Vector3(1.5, 0.16, 1.5), 0.02, ["earth", "earth", "earth"], 0, EARTH)
				look.y = 0.05
				high = 2.3
			"all":
				_stone(Vector3(-0.55, 0, 0.9))
				_plaster(Vector3(0, 0, 0))
				_timber(Vector3(0.75, 0, -1.0))
				high = 3.5
		var lamp := grid.add(Vector2(1.0, 1.15), Color(1.0, 0.769, 0.502).srgb_to_linear() * 2.6 * float(now.lamps), 3.4, 0.9)
		Iso3D.aim(cam, look, high * Iso3D.PX)
		cam.current = true
		for i in 14:  # (the light grid needs some drawings to settle)
			grid.step(0.05, Vector2.ZERO)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/look_%s.png" % [out, s.replace(":", "_")])
		grid.remove(lamp)
	quit()


func _stone(at: Vector3) -> void:
	_block(at + Vector3(0, 0.25, 0), Vector3(1.0, 0.58, 0.62), 0.016, ["stone", "stone", "stone"], 6, STONE)


func _plaster(at: Vector3) -> void:
	_block(at + Vector3(0, 0.53, 0), Vector3(1.15, 1.1, 0.26), 0.030, ["plaster", "plaster", "plaster"], 0, PLASTER)


func _timber(at: Vector3) -> void:  # a beam in the dark oak of kit v3, and two of its boards
	var wood := ["timber_end", "timber", "timber"]
	_block(at + Vector3(0, 0.14, -0.16), Vector3(1.5, 0.30, 0.30), 0.014, wood, 1, OAK)
	_block(at + Vector3(0.05, 0.045, 0.28), Vector3(1.4, 0.09, 0.26), 0.010, wood, 0, BOARD)
	_block(at + Vector3(-0.08, 0.045, 0.57), Vector3(1.4, 0.09, 0.26), 0.010, wood, 0, BOARD * 0.9)


## A block with round worn edges. `chips` > 0: that many pieces are broken off its edges and corners (shape, not picture).
## faces: what the sides along x, y and z wear.
func _block(at: Vector3, size: Vector3, worn: float, faces: Array, chips: int, tint: Color) -> MeshInstance3D:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([size, chips, snappedf(at.z, 0.01)])
	var h := size * 0.5
	var bites: Array[Vector4] = []  # a ball that took a bit out: its middle, its size
	for i in chips * 3:
		var n := Vector3(signf(dice.randf() - 0.5), 1.0 if dice.randf() < 0.75 else -1.0, signf(dice.randf() - 0.5))
		var spot := n * h
		if i % 3 != 0:  # on an edge, not a corner
			var k: int = [0, 2, 1][dice.randi() % 3]
			spot[k] = dice.randf_range(-0.85, 0.85) * h[k]
			n[k] = dice.randf_range(-0.3, 0.3)
		n = (n + Vector3(dice.randfn(0, 0.3), dice.randfn(0, 0.3), dice.randfn(0, 0.3))).normalized()
		var ball := dice.randf_range(0.07, 0.20)
		var mid := spot + n * (ball - dice.randf_range(0.022, 0.050))
		bites.append(Vector4(mid.x, mid.y, mid.z, ball))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 0
	for axis in 3:
		for side: float in [-1.0, 1.0]:
			var ua: int = [2, 0, 0][axis]
			var va: int = [1, 2, 1][axis]
			if String(faces[axis]).begins_with("timber") and size[va] > size[ua]:
				var swap := ua
				ua = va
				va = swap
			var us := _steps(h[ua], worn)
			var vs := _steps(h[va], worn)
			var skin_id := FACES.find(faces[axis])
			var span: float = SPAN[faces[axis]]
			var slide := Vector2(0.5, 0.5) if faces[axis] == "timber_end" else Vector2(dice.randf(), dice.randf())
			for v in vs:
				for u in us:
					var p := Vector3.ZERO
					p[axis] = side * h[axis]
					p[ua] = u
					p[va] = v
					var flat_uv := Vector2(u, -v) / span + slide
					var inner := Vector3(clampf(p.x, worn - h.x, h.x - worn), clampf(p.y, worn - h.y, h.y - worn), clampf(p.z, worn - h.z, h.z - worn))
					var off := p - inner
					if off.length() > 0.0001:
						p = inner + off.normalized() * worn
					for c in bites:
						var way := p - Vector3(c.x, c.y, c.z)
						if way.length() < c.w:
							p += way.normalized() * (c.w - way.length()) * 0.9
					st.set_uv(flat_uv)
					st.set_color(Color(tint.r, tint.g, tint.b, (skin_id + 0.5) / 64.0))
					st.set_smooth_group(0)
					st.add_vertex(p)
			var w := us.size()
			var turned := (Vector3.AXIS_X if axis == 0 else 0)
			var e1 := Vector3.ZERO
			e1[ua] = 1.0
			var e2 := Vector3.ZERO
			e2[va] = 1.0
			var flip := (e1.cross(e2)[axis] * side) > 0.0
			for j in vs.size() - 1:
				for i in w - 1:
					var a := count + j * w + i
					for k: int in ([a, a + w, a + 1, a + 1, a + w, a + w + 1] if flip else [a, a + 1, a + w, a + 1, a + w + 1, a + w]):
						st.add_index(k)
			count += w * vs.size()
	st.generate_normals()
	st.generate_tangents()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.position = at
	mi.material_override = skin
	place.add_child(mi)
	return mi


## A round log along x, in its bark; the end is sawn.
func _log(at: Vector3, thick: float, long: float, face: String, tint: Color) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var around := 28
	for i in 13:
		for k in around + 1:
			var a := TAU * k / around
			var out := Vector3(0, cos(a), sin(a))
			st.set_normal(out)
			var uv := Vector2(float(k) / around * roundf(TAU * thick / 1.5 * 1.0 + 0.5), (float(i) / 12 - 0.5) * long / SPAN[face] + at.y * 2.3)
			st.set_uv(uv if face == "bark" else Vector2(uv.y, uv.x))  # (bark runs along V, a peeled log along U)
			st.set_color(Color(tint.r, tint.g, tint.b, (FACES.find(face) + 0.5) / 64.0))
			st.add_vertex(Vector3((float(i) / 12 - 0.5) * long, 0, 0) + out * thick * (1.0 + 0.03 * sin(a * 2.0 + i * 0.5)))
	for i in 12:
		for k in around:
			var a := i * (around + 1) + k
			for n: int in [a, a + around + 1, a + 1, a + 1, a + around + 1, a + around + 2]:
				st.add_index(n)
	st.generate_tangents()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.position = at
	mi.material_override = skin
	place.add_child(mi)
	var end := SurfaceTool.new()
	end.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in around:
		for v: Vector2 in [Vector2.ZERO, Vector2.from_angle(TAU * k / around), Vector2.from_angle(TAU * (k + 1) / around)]:
			end.set_normal(Vector3.RIGHT)
			end.set_uv(v * 0.45 + Vector2(0.5, 0.5))
			end.set_color(Color(0.62, 0.56, 0.50, 3.5 / 64.0))
			end.add_vertex(Vector3(long * 0.5, v.y * thick * 0.985, v.x * thick * 0.985))
	end.generate_tangents()
	var cap := MeshInstance3D.new()
	cap.mesh = end.commit()
	cap.position = at
	cap.material_override = skin
	place.add_child(cap)


func _steps(half: float, worn: float) -> PackedFloat32Array:
	var out := PackedFloat32Array([-half, -half + worn * 0.35, -half + worn * 0.7, -half + worn])
	var n := maxi(2, roundi((half - worn) * 2.0 / 0.03))
	if n > 60:
		n = 60
	for i in range(1, n):
		out.append(lerpf(-half + worn, half - worn, float(i) / n))
	out.append_array([half - worn, half - worn * 0.7, half - worn * 0.35, half])
	return out
