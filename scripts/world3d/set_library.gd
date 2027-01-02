class_name SetLibrary
extends RefCounted
## Loads sets: finished buildings with their stored light (docs/plans/world_rebuild/GUIDE.md 5.1).
## request() starts loading on another thread, ready() says when it is there, then parts() and light() give it out.
## The last KEEP sets stay in memory; older ones that no SetNode uses go, unless a house still waits to be put up with them.

const DATA := "res://data/world3d/sets/%s.json"
const FILES := "res://assets/world3d/sets/%s/%s"
const LIBRARY := "res://assets/world3d/library/%s"
const TWINS := {"_m": "models_in", "_o": "models_out", "_b": "models_big", "_f": "models_fine", "_h": "models_home"}  # the end of a part's name -> its picture array
const KEEP := 12
const WALLS := ["in_walls", "front_wall", "up_front", "up_in_room"]  # the parts a skin changes (SETS.md, "Skins")
const WORN := {"adobe": 5}  # the skins the game puts on -> the layer of their floor, for which the boards are joined (tools/world3d/join_floors.gd)

static var _info := {}  # id -> the json of data/world3d/sets
static var _loaded := {}  # "id_plan" -> {parts, light, users}
static var _wanted := {}  # "id_plan" -> the files on their way
static var _books := {}  # "id_plan" -> [task, [its json, {state: SetProbes}]]: read on another thread
static var _awaited := {}  # "id_plan" -> how many houses wait to be put up with it
static var _order: Array[String] = []  # the longest unused first
static var _materials := {}
static var _held := {}  # the picture arrays, path -> texture: never loaded in the middle of the game
static var _bare: Shader


static func info(id: String) -> Dictionary:
	if not _info.has(id):
		var path := DATA % id
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
		if not d is Dictionary:
			push_error("no set " + id)
			d = {}
		_info[id] = d
	return _info[id]


## The value of the plan if it has one of its own, else what both plans share (solid, lamps, spills, fx, props, sign, focal).
static func of_plan(id: String, plan: String, key: String) -> Variant:
	var d := info(id)
	var own: Dictionary = d.get(plan, {})
	return own.get(key, d.get(key))


## Which plan and whether swapped, for the side the street is on (GUIDE.md 3.4).
static func plan_of(side: String) -> String:
	return "front" if side in ["S", "E"] else "back"


static func swapped(side: String) -> bool:
	return side in ["E", "W"]


static func _files(id: String, plan: String) -> Array[String]:
	var base := FILES % [id, id + "_" + plan]
	return [base + ".glb", base + "_a.png", base + "_b.png", base + "_m.png"]


static func exists(id: String, plan: String) -> bool:
	return ResourceLoader.exists(_files(id, plan)[0])


static func request(id: String, plan: String) -> void:
	var key := id + "_" + plan
	if _loaded.has(key) or _wanted.has(key):
		return
	var files := _files(id, plan)
	for a: String in ["library"] + TWINS.values():
		files.append_array(_pictures(a).filter(func(p: String) -> bool: return not _held.has(p)))
	for f in files:
		if ResourceLoader.load_threaded_request(f) != OK:
			push_error("cannot load " + f)
	_wanted[key] = files
	var book: Array = []
	_books[key] = [WorkerThreadPool.add_task(_read.bind(files[0].replace(".glb", ".json"), book), true, "SetLibrary"), book]  # (high priority: _take() waits for it, see KitHouse.request)


static func _pictures(array: String) -> Array[String]:
	return [LIBRARY % (array + "_albedo.png"), LIBRARY % (array + "_nrm.png")]


## Picture arrays that stay in memory: ask() starts loading them, hold() waits for them. Both behind the loading screen.
static func ask(arrays: Array[String]) -> void:
	for a in arrays:
		for p in _pictures(a):
			if not _held.has(p):
				ResourceLoader.load_threaded_request(p)


## Has all come that ask() asked for? (Then hold() takes no time.)
static func came(arrays: Array[String]) -> bool:
	for a in arrays:
		for p in _pictures(a):
			if not _held.has(p) and ResourceLoader.load_threaded_get_status(p) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				return false
	return true


static func hold(arrays: Array[String]) -> void:
	for a in arrays:
		for p in _pictures(a):
			if not _held.has(p):
				_held[p] = ResourceLoader.load_threaded_get(p)


static func ready(id: String, plan: String) -> bool:
	var key := id + "_" + plan
	if _loaded.has(key):
		return true
	if not _wanted.has(key):
		return false
	for f: String in _wanted[key]:
		if ResourceLoader.load_threaded_get_status(f) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	if not WorkerThreadPool.is_task_completed(_books[key][0]):
		return false
	_take(id, plan)
	return true


## [{name, mesh}] of the plan. Waits for the files if they are not there yet.
static func parts(id: String, plan: String) -> Array[Dictionary]:
	return _entry(id, plan).parts


## {a, b, m: Texture2D, range_a, range_b, range_m: Vector3, probes: {state: SetProbes}}
static func light(id: String, plan: String) -> Dictionary:
	return _entry(id, plan).light


static func _entry(id: String, plan: String) -> Dictionary:
	var key := id + "_" + plan
	if not _loaded.has(key):
		request(id, plan)
		_take(id, plan)
	_order.erase(key)
	_order.append(key)
	return _loaded[key]


static func _take(id: String, plan: String) -> void:
	var key := id + "_" + plan
	var got: Array[Resource] = []
	for f: String in _wanted[key]:
		got.append(ResourceLoader.load_threaded_get(f))
		if f.begins_with(LIBRARY.get_base_dir()):
			_held[f] = got[-1]
	_wanted.erase(key)
	var list: Array[Dictionary] = []
	if got[0] is PackedScene:
		var root := (got[0] as PackedScene).instantiate()
		for n in root.find_children("*", "MeshInstance3D", true, false):
			list.append({"name": String(n.name), "mesh": (n as MeshInstance3D).mesh})
		root.free()
	WorkerThreadPool.wait_for_task_completion(_books[key][0])
	var about: Dictionary = _books[key][1][0]
	var shine := {"a": got[1], "b": got[2], "m": got[3], "probes": _books[key][1][1]}
	_books.erase(key)
	for k: String in ["range_a", "range_b", "range_m"]:
		var r: Array = about.get(k, [1.0, 1.0, 1.0])
		shine[k] = Vector3(r[0], r[1], r[2])
	_loaded[key] = {"parts": list, "light": shine, "users": 0}
	_order.append(key)
	_trim()


static func _read(path: String, book: Array) -> void:
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	var about: Dictionary = d if d is Dictionary else {}
	var probes := {}
	var air: Dictionary = about.get("probes", {})
	for state: String in air:
		probes[state] = SetProbes.new(air[state])
	book.append_array([about, probes])


## A SetNode says that it uses a plan (+1) or is done with it (-1).
static func use(id: String, plan: String, by: int) -> void:
	var key := id + "_" + plan
	if _loaded.has(key):
		_loaded[key].users = maxi(0, int(_loaded[key].users) + by)
		_trim()


## A house waits for a plan (+1), or has got it or waits no more (-1). Until then it stays in memory: in a town with more than KEEP different houses the
## ones that were ready first went out again before their turn came, and their ground stayed bare for good (S6-108).
static func wait_for(id: String, plan: String, by: int) -> void:
	var key := id + "_" + plan
	var n := int(_awaited.get(key, 0)) + by
	if n > 0:
		_awaited[key] = n
	else:
		_awaited.erase(key)
	if by > 0:
		request(id, plan)


static func _trim() -> void:
	var i := 0
	while _loaded.size() > KEEP and i < _order.size():
		var key := _order[i]
		if int(_loaded[key].users) > 0 or _awaited.has(key) or i == _order.size() - 1:
			i += 1
			continue
		_order.remove_at(i)
		_loaded.erase(key)
		for m: String in _materials.keys():
			if m.begins_with(key + "/"):
				_materials.erase(m)


## The game closes: waits for the files that are still loading.
static func finish_loads() -> void:
	for key: String in _wanted:
		for f: String in _wanted[key]:
			ResourceLoader.load_threaded_get(f)
		WorkerThreadPool.wait_for_task_completion(_books[key][0])
	_wanted.clear()
	_books.clear()


static func count() -> int:
	return _loaded.size()


## One material per set, plan, placement and picture array; what differs from building to building are instance uniforms.
## `skin`: the walls in another surface, the stored light stays.
static func material(id: String, plan: String, swap: bool, part: String, skin := "") -> ShaderMaterial:
	var twin: String = TWINS.get(part.right(2), "library")
	if not (part in WALLS and wears(id, skin)):
		skin = ""
	var key := "%s_%s/%s%s%s" % [id, plan, twin, "_swapped" if swap else "", skin]
	if not _materials.has(key):
		var shine := light(id, plan)
		var m := set_material(twin)
		m.set_shader_parameter("light_a", shine.a)
		m.set_shader_parameter("light_b", shine.m if swap else shine.b)
		m.set_shader_parameter("range_a", shine.range_a)
		m.set_shader_parameter("range_b", shine.range_m if swap else shine.range_b)
		if skin != "":
			var drawn := PackedInt32Array(range(64))
			var to: Dictionary = info(id).skins[skin]
			for layer: String in to:
				drawn[int(layer)] = int(to[layer])
			m.set_shader_parameter("use_skin", true)
			m.set_shader_parameter("skin", drawn)
		_materials[key] = m
	return _materials[key]


## Does the game put this skin on this set?
static func wears(id: String, skin: String) -> bool:
	return WORN.has(skin) and (info(id).get("skins", {}) as Dictionary).has(skin)


## The file with the joined floors of a plan: a MeshLibrary, its items named like the parts they stand for.
static func floors_file(id: String, plan: String) -> String:
	return FILES % [id, "%s_%s_joined.res" % [id, plan]]


## A new set_lit material with one of the picture arrays. For things without stored light set `stored` to false.
static func set_material(array := "library") -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/set_lit.gdshader")
	for k: String in ["albedo", "nrm"]:
		var path := LIBRARY % ("%s_%s.png" % [array, k])
		if ResourceLoader.exists(path):
			m.set_shader_parameter("lib_" + k, load(path))
		else:
			push_error("no picture array " + path)
	return m


## The houses wear surfaces of their own (library.py: FACES and PLAIN), so that work on them never changes a finished set. m: from set_material().
static func outside(m: ShaderMaterial) -> ShaderMaterial:
	var skin := PackedInt32Array(range(64))
	for k in 8:
		skin[26 + k] = 64 + k  # face_stone, face_plaster ... of library_faces.json
	for k in 3:
		skin[34 + k] = 77 + k  # face_log, face_adobe, face_castle
	var plain := [2, 3, 4, 7, 24]
	for k in plain.size():
		skin[plain[k]] = 72 + k  # the stones without painted joints
	m.set_shader_parameter("use_skin", true)
	m.set_shader_parameter("skin", skin)
	return m


## The owner's models outdoors. Their pictures were painted with light and shade in them: full sun on top burns the bright parts and blackens the dark.
static func painted(m: ShaderMaterial) -> ShaderMaterial:
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 1.0)
	return m


## The material of loose things in rooms (Pieces3D), one per picture array.
static func piece_material(array: String) -> ShaderMaterial:
	var key := "pieces/" + array
	if not _materials.has(key):
		var m := set_material(array)
		m.set_shader_parameter("stored", false)
		m.set_shader_parameter("probed", true)
		_materials[key] = m
	return _materials[key]
