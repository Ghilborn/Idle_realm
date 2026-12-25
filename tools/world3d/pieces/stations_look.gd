extends SceneTree
## Pictures of the stations of smithy and store in the game's light and angle (stages/stage_2.md, S2-08).
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 1500x1100 --script res://tools/world3d/pieces/stations_look.gd -- --out=/tmp/st SHOT ...
##   SHOT  what : hour [: block size]      what: sheet, smithy, store, or pieces by name: anvil,tongs:12:0.0625

const KIT := "res://assets/world3d/kit/%s.glb"
## The rooms, north wall at z = 0, west wall at x = 0: [piece, x, z, turn] in cells, the middle of its cell. The turn is anticlockwise: 90 looks east.
const ROOMS := {
	"smithy": {"size": Vector2(8, 5), "floor": "floor_flags", "pieces": [
		["smelter", 1.15, 1.2, 0], ["coal", 2.6, 0.62, 0], ["bellows", 4.0, 0.95, 0], ["forge", 5.55, 0.65, 0], ["quench", 7.2, 0.62, 0],
		["horseshoes", 7.5, 0.62, 0], ["horseshoes", 6.5, 0.62, 0], ["blades", 0.62, 4.0, 90], ["tongs", 2.5, 0.62, 0], ["tongs", 3.5, 0.62, 0], ["anvil", 5.2, 2.6, 20]]},
	"store": {"size": Vector2(7, 5), "floor": "floor_boards", "pieces": [
		["shelf_jars", 0.6, 0.5, 0], ["shelf_cloth", 1.64, 0.5, 0], ["shelf_ropes", 2.68, 0.5, 0], ["shelf_jars", 3.72, 0.5, 0], ["seeds", 4.8, 0.5, 0], ["seeds", 5.86, 0.5, 0],
		["ladder", 2.16, 0.55, 0], ["ladder_rail", 1.16, 0.55, 0], ["ladder_rail", 3.16, 0.55, 0],
		["counter", 1.5, 2.6, 0], ["counter_goods", 2.5, 2.6, 0], ["counter", 3.5, 2.6, 0], ["counter_scales", 4.5, 2.6, 0], ["lamp", 3.0, 2.6, 0]]},
}
const ORDER := ["forge", "smelter", "bellows", "quench", "anvil", "coal", "blades", "tongs", "horseshoes", "counter", "counter_scales", "counter_goods", "shelf_jars", "shelf_cloth", "shelf_ropes", "seeds", "ladder", "lamp"]

const GAP := Vector2(1.35, 3.3)  # between two in a row, between the rows

var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/stations.json"))
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var place: Node3D
var dress := {}
var lights: Array = []
var out := "/tmp/st"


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
	for n: Node in [clock.sun, grid, cam]:
		root.add_child(n)
	Iso3D.origin = Vector2i.ZERO
	for array: String in ["library", "models_in"]:
		dress[array] = SetLibrary.set_material(array)
		if array == "library":  # as in a kit house
			SetLibrary.outside(dress[array])
		dress[array].set_shader_parameter("stored", false)
	for s in shots:
		await _shot(s)
	quit()


func _put(path: String, at: Transform3D, array: String, fire: Dictionary) -> void:
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	if doc.append_from_file(ProjectSettings.globalize_path(path), state) != OK:
		print("ERROR no ", path)
		return
	var scene := doc.generate_scene(state)
	for old: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := MeshInstance3D.new()
		mi.mesh = old.mesh
		mi.material_override = dress[array]
		mi.transform = at
		place.add_child(mi)
		mi.set_instance_shader_parameter("fire_a", fire.A)
		mi.set_instance_shader_parameter("fire_b", fire.B)
	scene.free()


## One of the kit's floors as KitHouse lays it, or a plain ground for the sheet.
func _floor(mesh: String, r: Rect2, fire: Dictionary) -> void:
	var cells := {}
	var whose := {}
	for x in int(r.size.x):
		for z in int(r.size.y):
			cells[Vector2i(x, z)] = true
			whose[Vector2i(x, z)] = 0
	var model := {}
	if mesh == "plain":
		var q := KitHouse.Quads.new()
		q.lay(Rect2(Vector2.ZERO, r.size), 0.0, true, Rect2(Vector2.ZERO, r.size / 3.0), Color(0.30, 0.29, 0.27, 27.5 / 64.0))
		model = q.model()
	else:
		model = KitHouse._boards(cells, whose, Vector2i.ZERO, -KitHouse.FLOOR) if mesh == "floor_boards" else KitHouse._slabs(cells, Vector2i.ZERO, -KitHouse.FLOOR, true)
	var mesh_ := ArrayMesh.new()
	mesh_.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, model.arrays)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh_
	mi.material_override = dress.library
	mi.position = Vector3(r.position.x, 0, r.position.y)
	place.add_child(mi)
	mi.set_instance_shader_parameter("fire_a", fire.A)
	mi.set_instance_shader_parameter("fire_b", fire.B)


func _piece(name: String, at: Transform3D, fire: Dictionary, lamps: float) -> void:
	var d: Dictionary = about[name]
	_put(KIT % d.mesh, at, d.array, fire)
	for q: Array in d.get("fx", []):
		var fx := Fx3D.make(q[0], at * Vector3(q[1], q[2], q[3]), q[4])
		place.add_child(fx)
	if d.has("lamp"):
		var l: Array = d.lamp
		var p: Vector3 = at * Vector3(l[1], l[2], l[3])
		var colour: Color = KitLight.CANDLE.srgb_to_linear() * 3.6 * lamps if l[0] == "B" else KitLight.WARM.srgb_to_linear() * 3.4 * maxf(lamps, 0.35)
		lights.append(grid.add(Vector2(p.x, p.z), colour, l[4], 1.0))


func _shot(what: String) -> void:
	var bits := what.split(":")
	var hour := float(bits[1]) if bits.size() > 1 else 12.0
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
	var fire := {"A": KitHouse._mean_one(KitLight.WARM), "B": KitHouse._mean_one(KitHouse.CANDLE) * lamps}
	var high := 6.0
	if ROOMS.has(bits[0]):
		var room: Dictionary = ROOMS[bits[0]]
		var mid := Vector3(room.size.x, 0, room.size.y) * 0.5
		_floor(room.floor, Rect2(-mid.x, -mid.z, room.size.x, room.size.y), fire)
		for i in int(room.size.x):
			_put(KIT % "timber_in_wall", Transform3D(Basis(), Vector3(i + 0.5, 0, 0.0) - mid), "library", fire)
		for i in int(room.size.y):
			_put(KIT % "timber_in_wall", Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0.0, 0, i + 0.5) - mid), "library", fire)
		for q: Vector3 in [Vector3(room.size.x, 1.2, 0.04), Vector3(0.04, 1.2, room.size.y)]:  # posts close the walls' open ends
			var post := MeshInstance3D.new()
			post.mesh = BoxMesh.new()
			(post.mesh as BoxMesh).size = Vector3(0.17, 2.41, 0.17)
			var brown := StandardMaterial3D.new()
			brown.albedo_color = Color(0.17, 0.11, 0.08)
			post.material_override = brown
			post.position = q - mid
			place.add_child(post)
		for q: Array in room.pieces:
			_piece(q[0], Transform3D(Basis(Vector3.UP, deg_to_rad(q[3])), Vector3(q[1], 0, q[2]) - mid), fire, lamps)
		high = 9.0
	else:
		var names: Array = ORDER if bits[0] == "sheet" else Array(bits[0].split(","))
		var wide := 6 if names.size() > 6 else names.size()
		for n in names.size():
			var c := n % wide - (wide - 1) * 0.5
			var r := n / wide - (ceili(names.size() / float(wide)) - 1) * 0.5
			# across the picture and down it: the camera looks from the south-east
			_piece(names[n], Transform3D(Basis(), Vector3(c * GAP.x + r * GAP.y, 0, -c * GAP.x + r * GAP.y)), fire, lamps)
		_floor("plain", Rect2(-14, -14, 28, 28), fire)
		high = 10.6 if names.size() > 6 else 1.9 + wide * 0.75
	Iso3D.aim(cam, Vector3(0, 0.8, 0), high * Iso3D.PX)
	cam.current = true
	for i in 30:
		grid.step(0.05, Vector2.ZERO)
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_").replace(",", "_").left(60)]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)
