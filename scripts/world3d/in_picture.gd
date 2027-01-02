class_name InPicture
extends Node3D
## Many small things of the chunks round the hero, drawn together: one MultiMesh for each mesh and material, however many chunks there are,
## and only of the squares of SQUARE cells that are in the picture (GUIDE.md 8.4). For what neither fades before the hero nor hides behind houses.

const SQUARE := 4  # cells
const MOVE := 2.0  # units the picture may move before the things are looked through again
const SHADOW := 3.0  # units round a thing where its shadow can lie

var _kinds := {}  # key -> {mesh, stuff, shadow, each, name}
var _chunks := {}  # chunk -> [[key, frame on the screen of the world's cells, packed places]]
var _drawn := {}  # key -> MultiMeshInstance3D
var _home := Vector2i(1 << 30, 0)  # the places are counted from here
var _middle := Vector2.INF
var _half := Vector2.ZERO


## `places`: from the corner of the chunk's first cell as Iso3D.place has it, `from` being that cell. `more`: 8 numbers for each (colour, custom data) or nothing.
func add(chunk: Vector2i, from: Vector2i, what: String, mesh: Mesh, stuff: Material, shadow: bool, places: Array, more := PackedFloat32Array()) -> void:
	if _home.x == 1 << 30:
		_home = Iso3D.origin
	var key := "%d %d %d" % [mesh.get_instance_id(), stuff.get_instance_id(), int(shadow)]
	if not _kinds.has(key):
		_kinds[key] = {"mesh": mesh, "stuff": stuff, "shadow": shadow, "each": 20 if not more.is_empty() else 12, "name": what}
	var world := Iso3D.place(from, 0.0) + Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	var home := Vector3(_home.x, 0.0, _home.y)
	var box := mesh.get_aabb()
	var squares := {}
	for i in places.size():
		var t: Transform3D = places[i]
		var s := Vector2i(floori(t.origin.x / SQUARE), floori(t.origin.z / SQUARE))
		t.origin += world
		var frame := ScreenSieve.frame(t * box)
		t.origin -= home
		var here: Dictionary = {}
		Plants3D.pack(here, "at", t)
		if not squares.has(s):
			squares[s] = [key, frame, PackedFloat32Array()]
		squares[s][1] = (squares[s][1] as Rect2).merge(frame)
		squares[s][2].append_array(here.at)
		if not more.is_empty():
			squares[s][2].append_array(more.slice(i * 8, i * 8 + 8))
	if not _chunks.has(chunk):
		_chunks[chunk] = []
	for s: Array in squares.values():
		_chunks[chunk].append([s[0], (s[1] as Rect2).grow(SHADOW) if shadow else s[1], s[2]])
	again()


func drop(chunk: Vector2i) -> void:
	if _chunks.erase(chunk):
		again()


## The things of a name that stand at `at` (from the chunk's first cell, as in add) are not drawn any more, or again.
func hide_at(chunk: Vector2i, from: Vector2i, what: String, at: Vector3, away: bool) -> void:
	var p := at + Iso3D.place(from, 0.0) + Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y) - Vector3(_home.x, 0.0, _home.y)
	for s: Array in _chunks.get(chunk, []):
		var kind: Dictionary = _kinds[s[0]]
		if kind.name != what or kind.each != 12:
			continue
		var list: PackedFloat32Array = s[2]
		for i in range(0, list.size(), 12):
			if absf(list[i + 3] - p.x) < 0.01 and absf(list[i + 11] - p.z) < 0.01 and away != (list[i + 7] < -2000.0):
				list[i + 7] += -4000.0 if away else 4000.0  # (so far down that no picture holds it)
		s[2] = list
	again()


## Look anew at the next chance.
func again() -> void:
	_middle = Vector2.INF


## `wide`: how much wider than high the picture is.
func look(cam: Camera3D, wide: float) -> void:
	position = Vector3(_home.x - Iso3D.origin.x, 0.0, _home.y - Iso3D.origin.y) if _home.x != 1 << 30 else Vector3.ZERO
	var middle := ScreenSieve.on_screen(cam.global_position + Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y))
	var half := Vector2(cam.size * 0.5 * wide, cam.size * 0.5)
	if middle.distance_squared_to(_middle) < MOVE * MOVE and half.is_equal_approx(_half):
		return
	_middle = middle
	_half = half
	show_in(Rect2(middle - half, half * 2.0).grow(MOVE))


func show_in(picture: Rect2) -> void:
	var lists := {}
	for squares: Array in _chunks.values():
		for s: Array in squares:
			if picture.intersects(s[1]):
				if not lists.has(s[0]):
					lists[s[0]] = PackedFloat32Array()
				lists[s[0]].append_array(s[2])
	for key: String in _drawn:
		_drawn[key].visible = lists.has(key)
	for key: String in lists:
		var k: Dictionary = _kinds[key]
		if not _drawn.has(key):
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = k.each == 20
			mm.use_custom_data = k.each == 20
			mm.mesh = k.mesh
			var node := MultiMeshInstance3D.new()
			node.name = k.name
			node.multimesh = mm
			node.material_override = k.stuff
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k.shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(node)
			_drawn[key] = node
		Plants3D.fill(_drawn[key].multimesh, lists[key], k.each)


## The names of what is in the chunks, seen or not.
func names() -> Dictionary:
	var out := {}
	for squares: Array in _chunks.values():
		for s: Array in squares:
			out[_kinds[s[0]].name] = true
	return out
