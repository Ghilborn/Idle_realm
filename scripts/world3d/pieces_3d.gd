class_name Pieces3D
extends Node3D
## Small things that are placed many times: one MultiMesh per kind and picture array (docs/plans/world_rebuild/GUIDE.md 5.3).
## put() all of them, then build(). Indoors the light comes from the room's probes, read once per piece by light().

const FILES := "res://assets/world3d/pieces/%s.glb"
const KIT := "res://assets/world3d/kit/%s.glb"  # what stands in rooms and, here and there, outdoors: "kit/<name>" in street.json
const LISTS := ["res://data/world3d/pieces/table_goods.json", "res://data/world3d/pieces/trees_town.json", "res://data/world3d/pieces/hedges_town.json", "res://data/world3d/pieces/desert.json"]
const DRESS := "res://data/world3d/dress.json"

var level := 0  # which mesh of a piece that has several (trees): 0 near, 1 a quarter of the triangles, 2 two crossed cards. Set it before build()

var _spots := {}  # id -> Array[Transform3D]
var _many := {}  # id -> MultiMeshInstance3D

static var _about := {}
static var _meshes := {}
static var _dress := {}
static var _leaf: ShaderMaterial
static var _leaf_still: ShaderMaterial


static func about() -> Dictionary:
	if _about.is_empty():
		for f: String in LISTS:
			_about.merge(JSON.parse_string(FileAccess.get_file_as_string(f)))
	return _about


static func dress_book() -> Dictionary:
	if _dress.is_empty():
		_dress = JSON.parse_string(FileAccess.get_file_as_string(DRESS))
	return _dress


## Whether things that stand in great numbers use their light mesh (<name>_lo): below High.
static func lighter() -> bool:
	return Quality3D.step < 4


static func file_of(id: String) -> String:
	return KIT % id.trim_prefix("kit/") if id.begins_with("kit/") else FILES % id


static func mesh_of(id: String, at_level := 0) -> Mesh:
	id = id.replace("campfire_lit", "campfire_out")  # (the flames of the old model are solid: the logs alone, under a real fire)
	if not _meshes.has(id):
		var root := (load(file_of(id)) as PackedScene).instantiate()
		_meshes[id] = root.find_children("*", "MeshInstance3D", true, false).map(func(m: Node) -> Mesh: return (m as MeshInstance3D).mesh)
		root.free()
	if at_level > 0 and _meshes[id].size() == 1 and ResourceLoader.exists(FILES % (id + "_lo")):  # (the things of a street keep their second level in a file of its own)
		return mesh_of(id + "_lo")
	return _meshes[id][mini(at_level, _meshes[id].size() - 1)]


## Everything with leaves shares one material (shaders/world3d/leaf.gdshader); wind and hero are globals (w3_wind, w3_hero).
static func leaf_material() -> ShaderMaterial:
	if _leaf == null:
		_leaf = SetLibrary.set_material()
		_leaf.shader = preload("res://shaders/world3d/leaf.gdshader")
		for k: String in ["leaves", "sprigs", "sprigs_nrm", "strands", "strands_nrm", "bark", "bark_nrm", "cards", "cards_nrm"]:
			_leaf.set_shader_parameter(k, load("res://assets/world3d/pieces/tr_%s.png" % k))
	return _leaf


## The same for what stands still in the wind: bushes, hedges, flowers and what climbs on houses (the owner, 2026-12-28: "I would rather have
## them not move if they move all the time"). They move again when there is weather.
static func still_material() -> ShaderMaterial:
	if _leaf_still == null:
		_leaf_still = leaf_material().duplicate()
		_leaf_still.set_shader_parameter("blows", 0.0)
	return _leaf_still


static func leaves_of(id: String) -> ShaderMaterial:
	return still_material() if id.contains("bush") or id.contains("hedge") or id.contains("bed") else leaf_material()


func put(id: String, at: Vector3, turn := 0.0, scale_ := 1.0) -> void:
	if not about().has(id):
		push_error("no piece called " + id)
		return
	if not _spots.has(id):
		var none: Array[Transform3D] = []
		_spots[id] = none
	_spots[id].append(Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(Vector3.ONE * scale_), at))


## Loose things on one slot of a set: a group from dress.json, by the dice of `rng`. `room`: how far from the middle they may stand; `turned`: a bar or shelf that does not run along x.
## A big table gets two groups; what would stand in something else is left out.
func fill(slot: String, at: Vector3, room: float, dressing: String, rng: RandomNumberGenerator, turned := 0.0) -> void:
	var taken: Array[Vector3] = []  # x, z, radius
	for i in 2 if slot == "table_top" and room > 0.4 else 1:
		_group(slot, at, room, dressing, rng, taken, turned)


func _group(slot: String, at: Vector3, room: float, dressing: String, rng: RandomNumberGenerator, taken: Array[Vector3], turned: float) -> void:
	var groups: Array = (dress_book().get(dressing, {}) as Dictionary).get(slot, [])
	var all := 0.0
	for g: Array in groups:
		all += float(g[0])
	var pick := rng.randf() * all
	for g: Array in groups:
		pick -= float(g[0])
		if pick > 0.0:
			continue
		var turn := rng.randf_range(0.0, 360.0) if slot == "table_top" else rng.randf_range(-8.0, 8.0) + turned
		for t: Array in g[1]:  # [id, how far out (1 = the edge), at which angle, height over the slot]
			var a := deg_to_rad(float(t[2]) + turn + rng.randf_range(-9.0, 9.0))
			var r := float(t[1]) * room
			var up: float = t[3] if t.size() > 3 else 0.0
			var x := cos(a) * r
			var z := sin(a) * r
			var wide: Array = (about().get(String(t[0]), {}) as Dictionary).get("size", [0.2, 0.2, 0.2])
			var own := maxf(wide[0], wide[2]) * 0.45
			if taken.any(func(q: Vector3) -> bool: return Vector2(q.x - x, q.y - z).length() < q.z + own):
				continue
			taken.append(Vector3(x, z, own))
			var face := rng.randf_range(0.0, 360.0) if slot == "table_top" else rng.randf_range(-35.0, 35.0)
			put(String(t[0]), at + Vector3(x, up, z), face)
		return


func build() -> void:
	for id: String in _spots:
		var list: Array[Transform3D] = _spots[id]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = mesh_of(id, level)
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, list[i])
			mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
		var mi := MultiMeshInstance3D.new()
		mi.name = id
		mi.multimesh = mm
		var leafy := String(about()[id].array) == "leaf"
		mi.material_override = leaves_of(id) if leafy else SetLibrary.piece_material(String(about()[id].array))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if leafy else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		_many[id] = mi


func ids() -> Array:
	return _spots.keys()


func count() -> int:
	var n := 0
	for id: String in _spots:
		n += _spots[id].size()
	return n


## Reads the light at every piece again: `read` gives the six colours of a place in this node's own space (SetProbes.read).
func light(read: Callable) -> void:
	for id: String in _many:
		var mm: MultiMesh = (_many[id] as MultiMeshInstance3D).multimesh
		for i in _spots[id].size():
			mm.set_instance_custom_data(i, pack(read.call((_spots[id][i] as Transform3D).origin + Vector3(0.0, 0.12, 0.0))))


## Six colours from +x, -x, +y, -y, +z, -z -> their mean, and in alpha the level way most light comes from (32 directions) with
## how much of it is one-sided (0 to 63).
static func pack(cube: Array[Vector3]) -> Color:
	var mean := (cube[0] + cube[1] + cube[2] * 1.5 + cube[3] * 0.5 + cube[4] + cube[5]) / 6.0
	var grey := maxf(mean.x + mean.y + mean.z, 0.0001)
	var d := Vector2((cube[0] - cube[1]).dot(Vector3.ONE), (cube[4] - cube[5]).dot(Vector3.ONE)) * 0.5 / grey
	var way := fposmod(d.angle() / TAU, 1.0)
	return Color(mean.x, mean.y, mean.z, floorf(clampf(d.length(), 0.0, 1.0) * 63.0) + floorf(way * 32.0) / 33.0)


## Hides or dissolves all of it with the room it is in, and passes the fires on to what glows.
func show_like(gone: float, fire: Dictionary) -> void:
	visible = gone < 0.999
	if not visible:
		return
	for id: String in _many:
		var mi: MultiMeshInstance3D = _many[id]
		mi.set_instance_shader_parameter("dissolve", gone)
		if about()[id].has("fire"):
			mi.set_instance_shader_parameter("fire_b", fire.B)
