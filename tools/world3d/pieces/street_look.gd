extends SceneTree
## Pictures of what stands in a street, on the town's paving in the game's light and angle (stages/stage_2.md, S2-11).
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 1600x1200 --script res://tools/world3d/pieces/street_look.gd -- --out=/tmp/street SHOT ...
##   SHOT  first:12  first:22  first:12:0.0625      the first few together at that hour, with voxel blocks of that size
##         stall_full:12  stall_empty  stall_open  stall_open_empty  stall_hero     the market stalls
##         close=st_well:12:0:2.6                    one, filling the picture: 2.6 units high
##         only=st_well,st_bench:12[:0.0625[:5]]     these, five to a row
##         sheet:12[:0.0625[:2]]                     all pieces of street.json in rows (the second page; 20 to a page)
##         only=st_cart,st_bench:12                  these in rows
##         st_well:12[:0.0625]                       one piece alone, large, beside a hero's height (1.65)

const PIECES := "res://assets/world3d/pieces/%s.glb"
const FIRST := [  # id, x, z, turn
	["st_stall_c_full", -1.7, -2.4, 0], ["st_street_light", 1.05, -1.5, 0], ["st_message_board", 3.0, -2.5, 0], ["st_flag_market", -3.6, -2.0, 0],
	["st_well", -0.35, 1.7, 0], ["st_wagon_full", 3.0, 1.35, 0], ["st_crates", -3.35, 0.6, 0], ["st_barrel", -2.5, 0.75, 20], ["st_barrel", -2.75, 1.35, 70],
	["st_hay_bale", -2.35, 3.0, 70], ["st_hay_bale", -1.75, 2.35, 160]]
const SHOWS := {  # the market stalls: stalls.py
	"stall_empty": [["st_stall", 0.0, 0.0, 0]],
	"stall_full": [["st_stall", 0.0, 0.0, 0], ["st_stall_goods", 0.0, 0.0, 0], ["st_stall_stores", 0.0, 0.0, 0]],
	"stall_hero": [["st_stall", 0.0, 0.0, 0], ["st_stall_goods", 0.0, 0.0, 0], ["st_stall_stores", 0.0, 0.0, 0], ["st_stall_flags", 0.0, 0.0, 0]],
	"stall_open": [["st_stall_open", 0.0, 0.0, 0], ["st_stall_open_goods", 0.0, 0.0, 0], ["st_stall_stores", 0.0, 0.0, 0]],
	"stall_open_empty": [["st_stall_open", 0.0, 0.0, 0]]}
const LAMPS := [["st_street_light", 2.45, 8.0], ["st_stall_c_full", 1.9, 2.0], ["st_stall", 1.9, 2.0], ["st_campfire_lit", 0.5, 6.0], ["st_brazier", 1.0, 4.0]]  # id, height, strength

var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/street.json"))
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var ground := Ground3D.new()
var place: Node3D
var skins := {}
var lights: Array = []
var out := "/tmp/street"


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
	root.add_child(ground)
	ground.low = -0.07  # (the stones' tops at the feet of the things)
	ground.setup_made(Rect2i(-2, -2, 4, 4), func(_c: Vector2i) -> int: return Ground3D.MAIN_STREET)
	ground.work(Vector2.ZERO, 0)
	for s in shots:
		await _shot(s)
	quit()


func _skin(id: String) -> ShaderMaterial:
	var array: String = about[id].array
	if not skins.has(array):
		var m := SetLibrary.set_material(array)
		m.set_shader_parameter("stored", false)
		skins[array] = SetLibrary.outside(m) if array == "library" else SetLibrary.painted(m)
	return skins[array]


func _put(id: String, x: float, z: float, turn: float) -> void:
	var node := (load(PIECES % id) as PackedScene).instantiate()
	var mi := MeshInstance3D.new()
	mi.mesh = (node.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	node.free()
	mi.material_override = _skin(id)
	mi.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), Vector3(x, 0, z))
	if ContactShade.has(id):
		mi.add_child(ContactShade.node(id))
	if id == "st_fountain":
		mi.add_child(FountainWater.node())
	place.add_child(mi)


func _shot(what: String) -> void:
	var bits := what.trim_prefix("close=").split(":")
	var close := what.begins_with("close=")
	var hour := float(bits[1])
	RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[2]) if bits.size() > 2 else 0.0)
	var now := clock.at(hour)
	clock.apply(now)
	for n: int in lights:
		grid.remove(n)
	lights.clear()
	if place != null:
		place.queue_free()
	place = Node3D.new()
	root.add_child(place)
	var all: Array = FIRST if bits[0] == "first" else SHOWS.get(bits[0], [[bits[0], 0.0, 0.0, 0]])
	var rows := bits[0] == "sheet" or bits[0].begins_with("only=")
	var span := 0.0
	if rows:
		var ids: Array = Array(bits[0].trim_prefix("only=").split(",")) if bits[0] != "sheet" else about.keys().filter(func(k: String) -> bool: return not k.begins_with("st_stall"))
		if bits[0] == "sheet":
			ids.sort_custom(func(a: String, b: String) -> bool: return float(about[a].size[1]) + float(about[a].size[0]) < float(about[b].size[1]) + float(about[b].size[0]))
			var page := int(bits[3]) if bits.size() > 3 else 1
			ids = ids.slice((page - 1) * 20, page * 20)
		all = []
		var wide := 0.0
		for id: String in ids:
			wide = maxf(wide, maxf(float(about[id].size[0]), float(about[id].size[2])) + 0.5)
		var n := int(bits[3]) if bits.size() > 3 and bits[0] != "sheet" else maxi(2, floori(sqrt(ids.size() * 0.85)))
		for i in ids.size():  # columns to the right on the screen, rows down it
			var u := (i % n - (n - 1) * 0.5) * wide * 1.02
			var v := (i / n - (ceilf(float(ids.size()) / n) - 1.0) * 0.5) * wide * 1.75
			all.append([ids[i], (u + v) * 0.70711, (v - u) * 0.70711, 0])
		span = n * wide * 1.02 + 0.6
	for p: Array in all:
		_put(p[0], p[1], p[2], p[3])
		for l: Array in LAMPS:
			if l[0] == p[0] and float(now.lamps) > 0.0:
				lights.append(grid.add(Vector2(p[1] + 0.3, p[2] + 0.5), KitHouse.CANDLE.srgb_to_linear() * float(l[2]) * 0.35 * float(now.lamps), 5.0, 1.0))
	if rows:
		Iso3D.aim(cam, Vector3(0, span * 0.065, 0), span * float(root.size.y) / float(root.size.x) * Iso3D.PX)
	elif SHOWS.has(bits[0]):
		Iso3D.aim(cam, Vector3(0.05, 1.05 if bits[0] != "stall_open" else 0.75, 0.0), 5.1 * Iso3D.PX)
	elif all.size() == 1:
		var size: Array = about[bits[0]].size
		var man := MeshInstance3D.new()
		var pill := CapsuleMesh.new()
		pill.radius = 0.22
		pill.height = 1.65
		man.mesh = pill
		man.position = Vector3(-float(size[0]) * 0.5 - 0.6, 0.82, 0.0)
		place.add_child(man)
		Iso3D.aim(cam, Vector3(-0.3, float(size[1]) * 0.45, 0), maxf(3.0, float(size[1]) + float(size[0]) + 0.8) * Iso3D.PX)
		if close:  # it alone, as large as it goes; the height of the view in units may stand third
			man.queue_free()
			Iso3D.aim(cam, Vector3(0, float(size[1]) * 0.45, 0), (float(bits[3]) if bits.size() > 3 else 2.4) * Iso3D.PX)
	else:
		Iso3D.aim(cam, Vector3(-0.1, 0.85, -0.2), 7.2 * Iso3D.PX)
	cam.current = true
	for i in 16:
		grid.step(0.05, Vector2.ZERO)
		ground.work(Vector2.ZERO, 0)
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_").replace("only=", "").replace("close=", "close_").left(60)]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)
