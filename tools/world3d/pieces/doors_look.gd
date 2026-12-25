extends SceneTree
## Pictures of the doors in the game's light and angle (stages/stage_2.md, S2-30): every kind closed, half open and open.
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 1500x1500 --script res://tools/world3d/pieces/doors_look.gd -- --out=/tmp/doors SHOT ...
##   SHOT  timber|stone : hour [: block size] [: back]      as stone:22  timber:12:0.0625  timber:12:0:back
##         kinds before it for those alone, larger: bar/timber:22  grille,curtain,bar/stone:12  (at night at most four, the light map is 24 units wide)
## The walls are test pieces from build/world3d/doors_walls (doors.py makes them).

const PIECES := "res://assets/world3d/pieces/%s.glb"
const WALLS := "res://build/world3d/doors_walls/wall_%s_%s.glb"
const STATES := [0.0, 0.45, 1.0]
const ROW := 4.6

var kinds: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/doors.json"))
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var place: Node3D
var material: ShaderMaterial
var lights: Array = []
var out := "/tmp/doors"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var shots: Array[String] = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		else:
			shots.append(a)
	DirAccess.make_dir_recursive_absolute(out)
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	root.add_child(we)
	clock.environment = we.environment
	clock.sun = SkyClock.make_sun()
	clock.live_sun = true
	root.add_child(clock.sun)
	root.add_child(grid)
	root.add_child(cam)
	Iso3D.origin = Vector2i.ZERO
	material = SetLibrary.set_material("library")
	material.set_shader_parameter("stored", false)
	for s in shots:
		await _shot(s)
	quit()


func _mesh(path: String) -> Mesh:
	var scene: Node
	if ResourceLoader.exists(path) and not path.contains("/build/"):
		scene = (load(path) as PackedScene).instantiate()
	else:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(ProjectSettings.globalize_path(path), state) != OK:
			print("ERROR no ", path)
			return null
		scene = doc.generate_scene(state)
	var found := scene.find_children("*", "MeshInstance3D", true, false)
	var mesh: Mesh = (found[0] as MeshInstance3D).mesh
	scene.free()
	return mesh


func _put(mesh: Mesh, at: Transform3D, fire: Vector3) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material
	mi.transform = at
	place.add_child(mi)
	mi.set_instance_shader_parameter("fire_b", fire)


## A leaf `share` open, in the space of its frame: swung to the north, or drawn towards its hinge.
static func leaf_at(kind: Dictionary, nth: int, share: float) -> Transform3D:
	var h: Array = kind.hinges[nth]
	var at := Vector3(h[0], h[1], h[2])
	if kind.moves == "draw":
		return Transform3D(Basis.from_scale(Vector3(lerpf(1.0, kind.opens, share), 1, 1)), at)
	return Transform3D(Basis(Vector3.UP, deg_to_rad(float(kind.opens) * share * (1.0 if nth == 0 else -1.0))), at)


func _shot(what: String) -> void:
	var bits := what.split(":")
	var only := bits[0].get_slice("/", 0) if bits[0].contains("/") else ""
	var wall := bits[0].get_slice("/", 1) if only != "" else bits[0]
	var hour := float(bits[1]) if bits.size() > 1 else 12.0
	var back := bits.size() > 3
	RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[2]) if bits.size() > 2 else 0.0)
	clock.apply(clock.at(hour))
	var lamps: float = clock.now.lamps if clock.now.has("lamps") else (1.0 if hour > 19 else 0.0)
	if place != null:
		place.free()
	for n: int in lights:
		grid.remove(n)
	lights.clear()
	place = Node3D.new()
	root.add_child(place)
	var names: Array = Array(only.split(",")) if only != "" else kinds.keys()
	var line := names.size() == 1
	var fire := KitHouse._mean_one(KitHouse.CANDLE) * lamps
	var wide := 0.0
	for k: String in names:
		wide += float(kinds[k].opening[0]) + (1.75 if k != "bar" else 3.6)
	var turn := Basis(Vector3.UP, PI if back else 0.0)
	for row in 3:
		var x := -wide * 0.5
		for k: String in names:
			var d: Dictionary = kinds[k]
			var half := float(d.opening[0]) * 0.5 + (0.875 if k != "bar" else 1.8)
			x += half
			var step := (row - 1) * (3.4 if line else ROW)
			var base := Transform3D(turn, Vector3(x + step, 0, 0.0 if line else step))
			_put(_mesh(WALLS % [wall, k]), base, fire)
			_put(_mesh(PIECES % d.frame), base, fire)
			for n in (d.leaves as Array).size():
				_put(_mesh(PIECES % d.leaves[n]), base * leaf_at(d, n, STATES[row]), fire)
			for side: float in [1.3, -1.3]:
				var p := base * Vector3(0.5, 0, side)
				lights.append(grid.add(Vector2(p.x, p.z), KitHouse.CANDLE.srgb_to_linear() * (1.5 if side > 0.0 else 2.4) * lamps, 3.6, 1.0))
			x += half
	var ground := GroundPatch.make(Rect2(-30, -30, 60, 60), Rect2(-99, -99, 1, 1), func(_x: float, _z: float) -> float: return 1.0, 3)
	ground.position.y = -0.012
	place.add_child(ground)
	var high := 9.0 if line else 7.0 + wide * 0.55
	Iso3D.aim(cam, Vector3.ZERO if line else Vector3(-1.5, 0, -1.5), high * Iso3D.PX)
	cam.current = true
	for i in 14:
		grid.step(0.05, Vector2.ZERO)
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_").replace("/", "_").replace(",", "_")]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)
