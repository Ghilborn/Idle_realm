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
		if a.begins_with("--sun="):
			continue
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
	material = SetLibrary.outside(SetLibrary.set_material("library"))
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


func _put(mesh: Mesh, at: Transform3D, fire: Vector3, dress := material) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = dress
	dress.set_shader_parameter("stored", false)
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


## The doors, windows and shop fronts in the old kit's look (doors_kit3.py, doors_kit.json), each in one cell of its wall, drawn at 300 pixels to a
## unit like the enlarged old picture. SHOT k3_door:12, k3_window:22, k3_shop:12:0.0625; k3_all:12 is the whole row at 100 pixels, k3_all_lo its second level.
func _kit3(what: String, name: String, hour: float) -> void:
	var fire := KitHouse._mean_one(KitHouse.CANDLE) * (1.0 if hour > 19 or hour < 6 else 0.0)
	var from := "res://build/world3d/doors_kit3/%s.glb"
	var dress := SetLibrary.outside(SetLibrary.set_material("library"))
	var whole: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/doors_kit.json"))
	var low := name.ends_with("_lo")
	var kind := name.trim_prefix("k3_").trim_suffix("_lo")
	if whole.has(kind):
		await _stone_kit(what, name, whole, fire, dress, from, low)
		return
	var book: Dictionary = whole.common
	var line: Array = ["door", "balcony", "shop", "shut", "window", "dormer", "dormer2", "window_in", "door_in"] if kind == "all" else [kind]
	var rows := 2 if kind == "all" else 1
	var wide := ceilf(float(line.size()) / rows)
	_put(_mesh(from % "k3_floor_f"), Transform3D(Basis(), Vector3(0, -0.004, 0)), Vector3.ZERO, dress)
	for i in line.size():
		var k: String = line[i]
		var x := (fmod(i, wide) - (wide - 1.0) * 0.5) * 1.35
		var row := floorf(i / wide)
		var at := Vector3(x + row * 2.2, 0, -row * 4.2 + 0.4) if rows > 1 else Vector3.ZERO
		if rows > 1:
			at = Vector3(x, 0, (0.5 - row) * -4.4)
		var inner := k.ends_with("_in")
		var base := k.trim_suffix("_in")
		var d: Dictionary = book["shop" if base == "shut" else base]
		var wall := "shop" if base == "shut" else base
		var spots: Array = [["k3_wall_%s_f" % wall, Vector3(0, -7.0 / 22.0 if wall in ["window", "dormer", "dormer2"] else 0.0, 0)]]
		var up := 7.0 / 22.0 if wall == "balcony" else 0.0
		if d.has("leaf"):
			var h: Array = d.hinge
			if inner:
				spots.append([d["in"], Vector3(0, up, 0)])
			else:
				spots.append([d.frame, Vector3(0, up, 0)])
			spots.append([d.leaf, Vector3(h[0], h[1] + up, h[2])])
		else:
			var y := 0.0 if wall == "shop" else (0.98 if wall == "window" else 1.0) - 7.0 / 22.0
			spots.append([d["in"] if inner else d.shut if base == "shut" else d.piece, Vector3(0, y, 0)])
		for q: Array in spots:
			var mesh := _mesh(from % (str(q[0]) + ("_lo" if low and not str(q[0]).begins_with("k3_") else "")))
			_put(mesh, Transform3D(Basis(), at + q[1]), fire, dress)
		if fire != Vector3.ZERO:
			lights.append(grid.add(Vector2(at.x + 0.3, at.z + 1.1), KitHouse.CANDLE.srgb_to_linear() * 1.5, 3.6, 1.0))
	Iso3D.aim(cam, Vector3(0, 1.2 if rows > 1 or kind != "window" else 1.05, 0), root.size.y / (190.0 if rows > 1 else 300.0) * Iso3D.PX)
	cam.current = true
	for i in 14:
		grid.step(0.05, Vector2.ZERO)
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_")]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)


## A stone, log or adobe house's door, window and door half open, each in a cell of the old kit's wall: SHOT k3_fieldstone:12
func _stone_kit(what: String, name: String, whole: Dictionary, fire: Vector3, dress: ShaderMaterial, from: String, low: bool) -> void:
	var style := name.trim_prefix("k3_").trim_suffix("_lo")
	var d: Dictionary = whole[style].door
	var w: Dictionary = whole[style].window
	var end := "_lo" if low else ""
	_put(_mesh(from % "k3_floor_f"), Transform3D(Basis(), Vector3(0, -0.004, 0)), Vector3.ZERO, dress)
	for i in 3:
		var at := Vector3((i - 1) * 1.45, 0, 0)
		var is_door := i != 1
		_put(_mesh(from % ("k3_%s_%s" % [style, "door" if is_door else "window"])), Transform3D(Basis(), at), fire, dress)
		if is_door:
			var h: Array = d.hinge
			_put(_mesh(from % (str(d.frame) + end)), Transform3D(Basis(), at), fire, dress)
			_put(_mesh(from % (str(d.leaf) + end)), Transform3D(Basis(Vector3.UP, deg_to_rad(d.opens * (0.75 if i == 2 else 0.0))), at + Vector3(h[0], h[1], h[2])), fire, dress)
		else:
			_put(_mesh(from % (str(w.piece) + end)), Transform3D(Basis(), at + Vector3(0, w.at[1], 0)), fire, dress)
		if fire != Vector3.ZERO:
			lights.append(grid.add(Vector2(at.x + 0.3, 1.1), KitHouse.CANDLE.srgb_to_linear() * 1.5, 3.6, 1.0))
	Iso3D.aim(cam, Vector3(0, 1.2, 0), root.size.y / 235.0 * Iso3D.PX)
	cam.current = true
	for i in 14:
		grid.step(0.05, Vector2.ZERO)
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_")]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)


func _shot(what: String) -> void:
	var bits := what.split(":")
	var only := bits[0].get_slice("/", 0) if bits[0].contains("/") else ""
	var wall := bits[0].get_slice("/", 1) if only != "" else bits[0]
	var hour := float(bits[1]) if bits.size() > 1 else 12.0
	var back := bits.size() > 3
	RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[2]) if bits.size() > 2 else 0.0)
	clock.apply(clock.at(hour))
	if OS.get_cmdline_user_args().has("--sun=old") and hour > 6 and hour < 19:  # the light the old kit was drawn in, from the upper left before the wall; S2-33 brings the sun there
		var way := -(Basis.from_euler(Iso3D.TILT * PI / 180.0) * Vector3(-0.75, 0.55, 0.55)).normalized()
		RenderingServer.global_shader_parameter_set("w3_sun_dir", way)
		clock.sun.basis = Basis.looking_at(way, Vector3.UP)
	var lamps: float = clock.now.lamps if clock.now.has("lamps") else (1.0 if hour > 19 else 0.0)
	if place != null:
		place.free()
	for n: int in lights:
		grid.remove(n)
	lights.clear()
	place = Node3D.new()
	root.add_child(place)
	if wall.begins_with("k3_"):
		await _kit3(what, wall, hour)
		return
	var names: Array = Array(only.split(",")) if only != "" else kinds.keys()
	var line := names.size() == 1
	var fire := KitHouse._mean_one(KitHouse.CANDLE) * lamps
	var wide := 0.0
	for k: String in names:
		wide += float(kinds[k].opening[0]) + (1.95 if k != "bar" else 3.4)
	var turn := Basis(Vector3.UP, PI if back else 0.0)
	for row in 3:
		var x := -wide * 0.5
		for k: String in names:
			var d: Dictionary = kinds[k]
			var half := float(d.opening[0]) * 0.5 + (0.975 if k != "bar" else 1.7)
			x += half
			var step := (row - 1) * (3.4 if line else ROW)
			var base := Transform3D(turn, Vector3(x + step, 0, 0.0 if line else step))
			_put(_mesh(WALLS % [wall, k]), base, fire)
			if k == "bar":  # the owner's counter has its own pictures
				_put(_mesh(WALLS % [wall, k + "_m"]), base, fire, SetLibrary.set_material("models_in"))
			_put(_mesh(PIECES % d.frame), base, fire)
			for n in (d.leaves as Array).size():
				var gathered: bool = d.has("drawn") and STATES[row] == 1.0  # an open curtain is a bundle of its own
				_put(_mesh(PIECES % (d.drawn if gathered else d.leaves[n])), base * leaf_at(d, n, 0.0 if gathered else STATES[row]), fire)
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
