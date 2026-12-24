class_name KitHouse
extends Node3D
## A tavern put together from small kit pieces, as today's generator plans it, with live light only (docs/plans/world_rebuild,
## S1-21). Same function names as SetNode, so the lab, the walkers and the camera do not care which of the two stands there.

const PLAN := "res://data/world3d/kit/tavern.json"
const KIT := "res://data/world3d/kit.json"
const FILES := "res://assets/world3d/kit/%s.glb"
const CANDLE := Color(1.0, 0.769, 0.502)  # ffc480 and ffa255, as in tavern_hearth
const WARM := Color(1.0, 0.635, 0.333)
const G := 2.40  # the ground storey
const OAK := 1.6  # units one picture of oak covers
const EVEN := Vector2(0.10, 0.12)  # how much of the hearth and of the lamps is everywhere in the room
const TOPS := {"round_table": 0.81, "booth": 0.79, "bar_counter": 1.165, "long_table": 0.78, "side_table": 0.775, "small_table": 0.775, "low_table": 0.46}
const PULL := {"bench": 0.22, "chair": 0.12, "settle": -0.35, "armchair": -0.15}  # how much nearer to the table than the middle of its cell

var id := "tavern_kit"
var cell := Vector2i.ZERO
var size := Vector2i(18, 12)
var state := "closed"
var lamps := 1.0
var strength := {"A": 1.0, "B": 1.0, "C": 1.0}
var fire := {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}
var by_itself := true
var clock: SkyClock
var dressing := ""
var swap := false
var melt_ms := 0.0

var _plan := {}
var _furniture: Array = []
var _parts := {}  # name -> Array[MeshInstance3D]
var _gone := {}
var _wait := {}
var _fx: Array = []
var _clock := 0.0
var _seed := 7
var _goods: Pieces3D
var _goods_tones: Array[Vector3] = []
var _grid: LightGrid
var _lamps: Array = []  # [number, colour, group, inside]
var _open_door: Array = []

static var _kit := {}
static var _meshes := {}
static var _numbers := {}  # name -> its surface arrays


func setup(at: Vector2i, random_seed := 7) -> void:
	cell = at
	_seed = random_seed
	place()
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	_plan = JSON.parse_string(FileAccess.get_file_as_string(PLAN))
	_furniture = _plan.layout.floors[0].furniture
	var spots := _spots()
	for list: Array in spots.values():
		for s: Array in list:
			mesh_of(s[0])  # (loaded here, melted on the other thread)
	var melted := {}
	var work := func() -> void:
		var t0 := Time.get_ticks_usec()
		for part: String in spots:
			melted[part] = melt(spots[part])
		melt_ms = (Time.get_ticks_usec() - t0) / 1000.0
	var task := WorkerThreadPool.add_task(work)
	WorkerThreadPool.wait_for_task_completion(task)
	for part: String in melted:
		_parts[part] = []
		for array: String in melted[part]:
			var mi := MeshInstance3D.new()
			mi.name = part + ("_m" if array == "models_in" else "")
			var one := ArrayMesh.new()
			one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, melted[part][array])
			mi.mesh = one
			mi.material_override = _material(array, part.begins_with("in_"))
			add_child(mi)
			_parts[part].append(mi)
		_gone[part] = goal(part, state)
		_wait[part] = 0.0
	_make_fx()
	dress("common")
	step(0.0)


func place() -> void:
	position = Iso3D.at(cell) - Vector3(0.5, 0.0, 0.5)


static func mesh_of(name_: String) -> Mesh:
	if not _meshes.has(name_):
		var root := (load(FILES % name_) as PackedScene).instantiate()
		_meshes[name_] = (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		root.free()
		_numbers[name_] = (_meshes[name_] as Mesh).surface_get_arrays(0)
	return _meshes[name_]


## All meshes of one part become one per picture array: {array: surface arrays}. list: [mesh name, Transform3D]. Works on the numbers
## that mesh_of() has fetched, so another thread may do it.
static func melt(list: Array) -> Dictionary:
	var out := {}
	for s: Array in list:
		var array := "models_in" if String(s[0]).ends_with("_m") else "library"
		var from: Array = _numbers[s[0]]
		var t: Transform3D = s[1]
		var turn := t.basis.orthonormalized()
		if not out.has(array):
			var empty := []
			empty.resize(Mesh.ARRAY_MAX)
			empty[Mesh.ARRAY_VERTEX] = PackedVector3Array()
			empty[Mesh.ARRAY_NORMAL] = PackedVector3Array()
			empty[Mesh.ARRAY_TANGENT] = PackedFloat32Array()
			empty[Mesh.ARRAY_COLOR] = PackedColorArray()
			empty[Mesh.ARRAY_TEX_UV] = PackedVector2Array()
			empty[Mesh.ARRAY_INDEX] = PackedInt32Array()
			out[array] = empty
		var to: Array = out[array]
		var first: int = to[Mesh.ARRAY_VERTEX].size()
		to[Mesh.ARRAY_VERTEX].append_array(t * (from[Mesh.ARRAY_VERTEX] as PackedVector3Array))
		to[Mesh.ARRAY_NORMAL].append_array(Transform3D(turn, Vector3.ZERO) * (from[Mesh.ARRAY_NORMAL] as PackedVector3Array))
		var tangents: PackedFloat32Array = from[Mesh.ARRAY_TANGENT].duplicate()
		for i in range(0, tangents.size(), 4):
			var v := turn * Vector3(tangents[i], tangents[i + 1], tangents[i + 2])
			tangents[i] = v.x
			tangents[i + 1] = v.y
			tangents[i + 2] = v.z
		to[Mesh.ARRAY_TANGENT].append_array(tangents)
		to[Mesh.ARRAY_COLOR].append_array(from[Mesh.ARRAY_COLOR])
		var uv: PackedVector2Array = from[Mesh.ARRAY_TEX_UV]
		if String(s[0]).begins_with("floor_"):  # the wood's grain runs on from cell to cell
			uv = Transform2D(0.0, Vector2(t.origin.x, t.origin.z) / OAK) * uv
		to[Mesh.ARRAY_TEX_UV].append_array(uv)
		var index: PackedInt32Array = from[Mesh.ARRAY_INDEX].duplicate()
		for i in index.size():
			index[i] += first
		to[Mesh.ARRAY_INDEX].append_array(index)
	return out


static func turned(degrees: float, at: Vector3, wide := 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)) * Basis.from_scale(Vector3(wide, 1.0, 1.0)), at)


## part -> [[mesh name, place]].
func _spots() -> Dictionary:
	var out := {}
	var put := func(part: String, mesh: String, t: Transform3D) -> void:
		if not out.has(part):
			out[part] = []
		out[part].append([mesh, t])
	var once := {}
	var eaves := INF  # where the roof begins
	for p: Dictionary in _plan.views.full:
		if _kit.pieces.get(p.id, {}).get("part", "") == "roof":
			eaves = minf(eaves, p.z)
	for view: String in ["full", "full_door", "inside"]:
		for p: Dictionary in _plan.views[view]:
			var k: Dictionary = _kit.pieces.get(p.id, {})
			if k.is_empty():
				push_error("no kit model for " + String(p.id))
				continue
			var part: String = k.part
			# the outside comes from the closed house, the room and the low walls from the open one
			var from: String = "inside" if part.begins_with("in_") or part == "stub" else ("full_door" if part == "front_door_open" else "full")
			if from != view:
				continue
			var turn := 0.0
			if k.turn is String:
				if k.turn == "wall" and p.has("dir"):
					turn = 90.0 if int(p.dir[0]) != 0 else 0.0
			else:
				turn = float(k.turn)
			var key := "%s %.2f %.2f %.1f" % [p.id, p.u, p.v, 0.0 if k.get("once", false) else p.z]
			if once.has(key):
				continue
			once[key] = true
			if part == "roof":
				part = "roof_%d" % clampi(roundi((float(p.z) - eaves) / 36.05), 0, 6)
			var mesh: String = k.mesh if k.mesh is String else k.mesh[posmod(hash([p.u, p.v, p.id]), 2)]
			put.call(part, mesh, turned(turn, Vector3(float(p.u) + 0.5, float(p.z) / Iso3D.PX_UP + float(k.get("up", 0.0)), float(p.v) + 0.5)))
	for z in size.y:
		for x in size.x:
			put.call("in_floor", "floor_" + "abcd"[posmod(x * 7 + z * 3 + (x * z) % 3, 4)], turned(0.0, Vector3(x + 0.5, 0.0, z + 0.5)))
	put.call("in_walls", "corner_in", turned(0.0, Vector3.ZERO))
	if not (_plan.layout.floors[0].stairs as Array).is_empty():
		put.call("in_furniture", "stairs", turned(0.0, Vector3(1.5, 0.0, 0.5)))
	for f: Dictionary in _furniture:
		_furnish(f, put)
	return out


func _furnish(f: Dictionary, put: Callable) -> void:
	const TURN := {"S": 0.0, "E": 90.0, "N": 180.0, "W": 270.0}
	var k: Dictionary = _kit.furniture.get(f.tag, {})
	if k.is_empty():
		push_error("no kit model for " + String(f.tag))
		return
	var at := Vector2(f.cell[0], f.cell[1])
	var big := Vector2(f.size[0], f.size[1])
	var mid := at + big * 0.5
	var turn: float = TURN[f.facing] + float(k.get("turn_add", 0.0))
	var part := "in_furniture"
	match String(f.tag):
		"bar_counter":
			var along := Vector2(1, 0) if f.facing in ["N", "S"] else Vector2(0, 1)
			var n := int(maxf(big.x, big.y))
			for i in n:
				var p := at + Vector2(0.5, 0.5) + along * float(i)
				put.call(part, k.mesh, turned(turn, Vector3(p.x, 0.0, p.y), 1.09))
			return
		"taproom_chair":
			var way: Vector2 = {"S": Vector2(0, 1), "N": Vector2(0, -1), "E": Vector2(1, 0), "W": Vector2(-1, 0)}[f.facing]
			mid -= way * 0.02
			turn += float(posmod(hash(f.cell), 17)) - 8.0
		"bench", "chair", "settle", "armchair":
			mid += ({"S": Vector2(0, 1), "N": Vector2(0, -1), "E": Vector2(1, 0), "W": Vector2(-1, 0)}[f.facing] as Vector2) * float(PULL[f.tag])
		"shelf":
			mid = at + (Vector2(big.x * 0.5, 0.02) if f.facing == "S" else Vector2(0.02, big.y * 0.5))
		"bookshelf":
			mid.x -= 0.1
		"cooking_pot":
			mid = at + Vector2(0.52, 0.0)
		"stool", "round_table":
			turn = float(posmod(hash(f.cell), 360))
		"carpet":
			mid = at + big * 0.5
	if f.has("edge"):
		mid = at + ({"N": Vector2(0.5, 0.0), "W": Vector2(0.0, 0.5)}[f.edge] as Vector2)
		if f.tag == "room_wall":
			part = "in_walls"
	put.call(part, k.mesh, turned(turn, Vector3(mid.x, 0.0, mid.y)))
	if TOPS.has(f.tag):
		for z: float in ([-1.3, 0.0, 1.3] if f.tag == "long_table" else [0.0]):
			put.call(part, "candles", turned(0.0, Vector3(mid.x, TOPS[f.tag], mid.y + z)))


static func _material(array: String, inside_: bool) -> ShaderMaterial:
	var m := SetLibrary.set_material(array)
	m.set_shader_parameter("stored", false)
	if inside_:
		m.set_shader_parameter("room", EVEN)
	return m


## Every table and the bar: [{at (own space), kind, tag}].
func _tops() -> Array:
	var out: Array = []
	for f: Dictionary in _furniture:
		if not TOPS.has(f.tag):
			continue
		var mid := Vector2(f.cell[0], f.cell[1]) + Vector2(f.size[0], f.size[1]) * 0.5
		if f.tag == "long_table":
			for z: float in [-1.3, 0.0, 1.3]:
				out.append({"at": Vector3(mid.x, TOPS[f.tag], mid.y + z), "slot": "table_top", "room": 0.34, "tag": f.tag})
		elif f.tag == "bar_counter":
			var long := Vector2(0, 1) if f.facing in ["E", "W"] else Vector2(1, 0)
			for s: float in ([-1.6, 0.0, 1.6] if maxi(int(f.size[0]), int(f.size[1])) > 3 else [0.0]):
				var p := mid + long * s
				out.append({"at": Vector3(p.x, TOPS[f.tag], p.y), "slot": "bar_top", "room": 0.34, "tag": f.tag, "turn": f.facing in ["E", "W"]})
		else:
			out.append({"at": Vector3(mid.x, TOPS[f.tag], mid.y), "slot": "table_top", "room": 0.28 if f.tag in ["small_table", "low_table", "side_table"] else 0.5, "tag": f.tag})
	return out


func _hearth() -> Vector3:
	for f: Dictionary in _furniture:
		if f.tag == "cooking_pot":
			return Vector3(f.cell[0] + 0.52, 0.0, f.cell[1])
	return Vector3.ZERO


func _make_fx() -> void:
	var h := _hearth()
	var list: Array = [["flame", h + Vector3(0.05, 0.18, 0.0), 0.56, "A", "in"], ["embers", h + Vector3(0.1, 0.3, 0.0), 1.0, "A", "in"],
		["chimney_smoke", Vector3(5.5, 8.9, 6.0), 1.0, "", "closed"], ["dust", Vector3(9.0, 1.0, 6.0), 1.0, "", "in"]]
	for t: Dictionary in _tops():
		if t.tag != "bar_counter":
			for c: Vector3 in [Vector3(-0.05, 0.13, 0.02), Vector3(0.06, 0.10, -0.03), Vector3(0.02, 0.07, 0.08)]:
				list.append(["candle", t.at + c, 1.0, "B", "in"])
	for f: Array in list:
		var node := Fx3D.make(f[0], f[1], f[2])
		add_child(node)
		_fx.append([node, f[3], f[4]])


func dress(to: String) -> void:
	dressing = to
	if _goods != null:
		_goods.queue_free()
	_goods = Pieces3D.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([id, _seed, to])
	for t: Dictionary in _tops():
		if t.get("turn", false):  # (a bar that runs south: its things stand along it)
			_goods.fill(t.slot, t.at, t.room, to, rng, 90.0)
		else:
			_goods.fill(t.slot, t.at, t.room, to, rng)
	add_child(_goods)
	_goods.build()
	_goods_tones.clear()


func storey() -> float:
	return G


func door() -> Vector2i:
	return cell + Vector2i(_plan.door[0], _plan.door[1])


func inside() -> Vector2i:
	return door() + Vector2i(0, -1)


func outside() -> Vector2i:
	return door() + Vector2i(0, 1)


## See SetNode.floors.
func floors() -> Array:
	const WAYS := {"S": Vector2i(0, 1), "N": Vector2i(0, -1), "E": Vector2i(1, 0), "W": Vector2i(-1, 0)}
	var one := {"solid": [], "furniture": [], "stairs": []}
	for f: Dictionary in _furniture:
		var big := Vector2i(f.size[0], f.size[1])
		if f.tag == "room_door":
			continue
		var at := cell + Vector2i(f.cell[0], f.cell[1])
		one.furniture.append({"tag": "chair" if f.tag == "armchair" else f.tag, "cell": at, "size": big, "way": WAYS[f.facing]})
		if f.tag in ["chair", "armchair"]:
			one.furniture[-1]["at"] = Vector2(at) + Vector2(WAYS[f.facing]) * float(PULL[f.tag])
	for s: Dictionary in _plan.layout.floors[0].stairs:
		for c: Array in s.cells:
			one.solid.append(cell + Vector2i(c[0], c[1]))
	return [one]


static func goal(part: String, in_state: String) -> float:
	return SetNode.goal(part, in_state)


func open(to: String) -> void:
	if to == state:
		return
	state = to
	for n: String in _parts:
		_wait[n] = SetNode.ROW_AFTER * int(n.substr(5, 1)) if n.begins_with("roof_") else 0.0


func busy() -> bool:
	for n: String in _parts:
		if not is_equal_approx(_gone[n], goal(n, state)):
			return true
	return false


func gone(part: String) -> float:
	return _gone.get(part, 1.0)


func swing(share: float) -> void:
	for pair: Array in [["front_door", share < 0.5], ["front_door_open", share >= 0.5]]:
		for mi: MeshInstance3D in _parts.get(pair[0], []):
			mi.set_meta("off", not pair[1])


func _process(delta: float) -> void:
	if by_itself:
		step(delta)


func wobble(group: String) -> float:
	var t := _clock + float({"A": 0.0, "B": 31.0, "C": 57.0}[group])
	return (sin(t * TAU * 1.7) + sin(t * TAU * 4.3 + 1.3) * 0.7 + sin(t * TAU * 9.1 + 4.1) * 0.4) / 2.1


static func _mean_one(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	return Vector3(l.r, l.g, l.b) * 3.0 / (l.r + l.g + l.b)


func step(delta: float) -> void:
	_clock += delta
	fire.A = _mean_one(WARM) * maxf(lamps, SetNode.BY_DAY) * float(strength.A) * (1.0 + wobble("A") * 0.16)
	fire.B = _mean_one(CANDLE) * lamps * float(strength.B) * (1.0 + wobble("B") * 0.05)
	for n: String in _parts:
		var to := goal(n, state)
		if _gone[n] != to:
			_wait[n] = maxf(0.0, _wait[n] - delta)
			if _wait[n] <= 0.0:
				_gone[n] = move_toward(_gone[n], to, delta / SetNode.OPENS_IN)
		for mi: MeshInstance3D in _parts[n]:
			mi.visible = _gone[n] < 0.999 and not mi.get_meta("off", n == "front_door_open")
			if mi.visible:
				mi.set_instance_shader_parameter("dissolve", _gone[n])
				mi.set_instance_shader_parameter("fire_a", fire.A)
				mi.set_instance_shader_parameter("fire_b", fire.B)
	for f: Array in _fx:
		var power: float = 1.0 if f[1] == "" else (fire[f[1]] as Vector3).length() / _mean_one(WARM if f[1] == "A" else CANDLE).length()
		Fx3D.shine(f[0], power if state == f[2] else 0.0)
	_light_goods()
	if _grid != null:
		var open_ := 1.0 - float(_gone.get("in_floor", 0.0))
		for l: Array in _lamps:
			var power: float = lamps if l[2] == "B" else maxf(lamps, SetNode.BY_DAY)
			var share := open_ if l[3] else 1.0 - open_
			_grid.tint(l[0], (l[1] as Color) * (power * share * float(strength[l[2]]) * (1.0 + wobble(l[2]) * (0.16 if l[2] == "A" else 0.05))))


func _light_goods() -> void:
	_goods.show_like(_gone.get("in_furniture", 1.0), fire)
	if not _goods.visible or clock == null or clock.now.is_empty():
		return
	var now: Array[Vector3] = [_mean_one(WARM) * maxf(lamps, SetNode.BY_DAY), _mean_one(CANDLE) * lamps, Vector3.ZERO, clock.now.sky, clock.now.sun,
		Vector3.ZERO if clock.live_sun else clock.now.sun]
	var same := _goods_tones.size() == 6
	for i in _goods_tones.size():
		same = same and now[i].distance_to(_goods_tones[i]) <= 0.03 * maxf(_goods_tones[i].length(), 0.05)
	if not same:
		_goods_tones = now
		_goods.light(func(p: Vector3) -> Array[Vector3]: return air(position + p, now))


## The light in the air: the even glow and a third of the sky. What the lamps throw comes from the light grid, in the shader.
func air(_p: Vector3, tones: Array[Vector3]) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for way: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		out.append(tones[3] * (0.62 + 0.38 * way.y) * 0.33 + (tones[0] * EVEN.x + tones[1] * EVEN.y) * (0.8 + 0.2 * way.y) + tones[4] * 0.16)
	return out


func walls() -> Array[Rect2]:
	var o := Vector2(position.x, position.z)
	var out: Array[Rect2] = []
	for r: Rect2 in [Rect2(0, 0, 0.3, 12), Rect2(17.7, 0, 0.3, 12), Rect2(0, 0, 18, 0.3), Rect2(0, 11.7, 8, 0.3), Rect2(9, 11.7, 9, 0.3)]:
		out.append(Rect2(r.position + o, r.size))
	return out


## All its lamps live in the grid: nothing is stored here.
func join(grid: LightGrid) -> void:
	_grid = grid
	grid.set_walls(self, walls())
	var o := Vector2(position.x, position.z)
	var h := _hearth()
	var add := func(at: Vector2, colour: Color, power: float, reach: float, group: String, in_room: bool, flame := 1.1) -> void:
		var c := colour.srgb_to_linear() * power
		_lamps.append([grid.add(o + at, c, reach, flame), c, group, in_room])
	add.call(Vector2(h.x + 0.75, h.z), WARM, 4.2, 8.5, "A", true, 1.6)
	for t: Dictionary in _tops():
		if t.tag != "bar_counter":
			var one := 0.45 if t.tag in ["long_table", "low_table"] else 1.0
			add.call(Vector2(t.at.x, t.at.z), CANDLE, 2.6 * one, 3.6, "B", true, 1.0)
	for z: float in [4.6, 6.4]:
		add.call(Vector2(1.2, z), CANDLE, 1.6, 4.0, "B", true, 1.2)
	add.call(Vector2(14.0, 1.7), CANDLE, 2.2, 3.0, "B", true, 1.0)
	add.call(Vector2(6.5, 1.1), CANDLE, 2.6, 4.0, "B", true, 1.4)
	for x: float in [8.5, 2.5, 6.5, 12.5, 16.5]:
		add.call(Vector2(x, 12.7), CANDLE, 2.4 if x == 8.5 else 1.2, 5.0 if x == 8.5 else 3.2, "B", false, 1.0)


func _exit_tree() -> void:
	if _grid != null and is_queued_for_deletion():
		_grid.clear_walls(self)
		for l: Array in _lamps:
			_grid.remove(l[0])
