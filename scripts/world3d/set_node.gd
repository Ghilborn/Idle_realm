class_name SetNode
extends Node3D
## One finished building in the 3D world: its parts, its stored light, its fires, and how it opens for the hero
## (docs/plans/world_rebuild/GUIDE.md 3.4, 3.5). Call step(delta) every frame, or leave `by_itself` on.

const COARSE := 0.08  # a closed house throws the shadow of a copy with far fewer triangles
const FULL_SHADE := 5  # from this quality step on that of itself (as KitHouse)
const SWAP := Basis(Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(1, 0, 0))
const OPENS_IN := 0.45  # seconds for a part to dissolve
const ROW_AFTER := 0.05  # the roof goes row by row, from the front eave to the ridge
const HOLE_R := 4.9  # units on the screen (HOLE of set_lit.gdshader, less its soft edge)
const VEILED := 0.85  # how far a house before the hero's room goes; its lit windows and its smoke go altogether
const BY_DAY := 0.6  # how strongly a fire that always burns shines at noon

var id := ""
var plan := "front"
var swap := false
var cell := Vector2i.ZERO  # the north-west corner of its rect
var size := Vector2i.ONE  # in the world: swapped where the set is
var state := "closed"  # closed, in, up_in
var lamps := 1.0  # how far the lamps are lit now, 0 by noon to 1 at night (SkyClock)
var strength := {"A": 1.0, "B": 1.0, "C": 1.0}  # 0 = out
var fire := {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}  # colour x strength now
var by_itself := true
var clock: SkyClock  # for the light on loose things
var dressing := ""
var skin := ""  # another surface on walls and floors: "adobe"
var veil := 0.0  # VEILED: it stands before the hero's room and is nearly gone
var hero := Vector3.INF  # where he stands, while there is a hole
var shelled := false  # closed, another house stands in its place (DesertShell)
var hole := 0.0  # 1: a soft hole round the hero, who is behind it (set_lit.gdshader)

var _rim: MeshInstance3D  # low walls and a floor that stay where the hole is (KitHouse.rim_made)
var _rim_job := []  # [the building, the task that makes them, what it made]
var _parts := {}  # name -> MeshInstance3D
var _shade := {}  # name -> the coarse copy that throws its shadow while the house is closed
var _gone := {}  # name -> how far dissolved, 0 to 1
var _wait := {}  # name -> seconds before it moves
var _tone := {}  # group -> colour with a mean of 1
var _always := {}
var _fx: Array = []  # [node, group or "", the state it shows in]
var _clock := 0.0
var _seed := 0.0
var _grid: LightGrid
var _seed_number := 0
var _floors_file := ""  # the joined floors on their way
var _goods: Pieces3D  # loose things on the ground floor's slots
var _goods_up: Pieces3D  # and upstairs
var _goods_tones: Array[Vector3] = []
var _spills: Array = []  # [number in the grid, colour]


## `side`: where the street is, S, E, N or W. `at`: the cell at the north-west corner of the building.
func setup(set_id: String, side: String, at: Vector2i, random_seed := 0) -> void:
	id = set_id
	plan = SetLibrary.plan_of(side)
	swap = SetLibrary.swapped(side)
	cell = at
	_seed_number = random_seed
	_seed = float(random_seed % 997) * 1.7
	var s: Array = SetLibrary.info(id).size
	size = Vector2i(s[1], s[0]) if swap else Vector2i(s[0], s[1])
	basis = SWAP if swap else Basis.IDENTITY
	place()
	_take_steps()
	_read_fires()
	for p in SetLibrary.parts(id, plan):
		var mi := MeshInstance3D.new()
		mi.name = p.name
		mi.mesh = p.mesh
		mi.material_override = SetLibrary.material(id, plan, swap, p.name)
		add_child(mi)
		if String(p.name).begins_with("in_") or String(p.name).begins_with("up_in_") or p.name == "stub":  # (stub: the cut front wall round the opened rooms)
			mi.set_instance_shader_parameter("indoors", 1.0)
		_parts[p.name] = mi
		_gone[p.name] = goal(p.name, state)
		_wait[p.name] = 0.0
		if goal(p.name, "closed") == 0.0:
			var dark := MeshInstance3D.new()
			dark.name = "Shade"
			dark.mesh = p.mesh
			dark.lod_bias = COARSE
			dark.material_override = KitHouse._plain()
			dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			mi.add_child(dark)
			_shade[p.name] = dark
	SetLibrary.use(id, plan, 1)
	_make_fx()
	var all: Array = SetLibrary.info(id).get("dress", [])
	if not all.is_empty():
		dress("common" if "common" in all else String(all[0]))
	step(0.0)


## Walls and floors in another material on the same stored light (SETS.md, "Skins"). A skin the game does not know, or the set has not, changes nothing.
func wear(to: String) -> void:
	if not SetLibrary.wears(id, to) or skin == to:
		return
	skin = to
	for n: String in _parts:
		(_parts[n] as MeshInstance3D).material_override = SetLibrary.material(id, plan, swap, n, skin)
	_floors_file = SetLibrary.floors_file(id, plan)
	if ResourceLoader.load_threaded_request(_floors_file) != OK:
		push_error("no joined floors " + _floors_file)
		_floors_file = ""


## Boards joined to one floor of clay, as soon as they are there (`now`: waits for them).
func _take_floors(now := false) -> void:
	if _floors_file == "" or not now and ResourceLoader.load_threaded_get_status(_floors_file) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	var all := ResourceLoader.load_threaded_get(_floors_file) as MeshLibrary
	_floors_file = ""
	for i in all.get_item_list() if all != null else PackedInt32Array():
		var mi: MeshInstance3D = _parts.get(all.get_item_name(i))
		if mi != null:
			mi.mesh = all.get_item_mesh(i)


## Other loose things on the same slots: poor, common, rich (SETS.md 5), by the building's own dice.
func dress(to: String) -> void:
	dressing = to
	for old: Pieces3D in [_goods, _goods_up]:
		if old != null:
			old.queue_free()
	_goods = Pieces3D.new()
	_goods_up = Pieces3D.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([id, _seed_number, to])
	var storey: float = SetLibrary.info(id).get("storey", 99.0)
	for p: Dictionary in value("props"):
		var at := Vector3(p.at[0], p.at[1], p.at[2])
		(_goods_up if at.y > storey - 0.2 else _goods).fill(p.slot, at, float(p.get("room", 0.3)), to, rng)
	for g: Pieces3D in [_goods, _goods_up]:
		add_child(g)
		g.build()
		for n in g.get_children():
			(n as GeometryInstance3D).set_instance_shader_parameter("indoors", 1.0)
	_goods_tones.clear()


func _light_goods() -> void:
	if _goods == null:
		return
	_goods.show_like(1.0 if state == "up_in" else _gone.get("in_furniture_m", _gone.get("in_furniture", goal("in_", state))), fire)
	_goods_up.show_like(_gone.get("up_in_furniture", 1.0), fire)
	if not (_goods.visible or _goods_up.visible):
		return
	var now: Array[Vector3] = []
	for g: String in ["A", "B", "C"]:
		now.append(_tone.get(g, Vector3.ZERO) * (maxf(lamps, BY_DAY) if _always.get(g, false) else lamps) * float(strength[g]))
	var d: Dictionary = clock.now if clock != null and not clock.now.is_empty() else {"sky_in": Vector3.ZERO, "sun_in": Vector3.ZERO}
	now.append(d.sky_in)
	now.append(d.sun_in)
	now.append(d.sun_in)  # (rooms have their own stored sun, also while a live one shines outside)
	var same := _goods_tones.size() == 6
	for i in _goods_tones.size():
		same = same and now[i].distance_to(_goods_tones[i]) <= 0.03 * maxf(_goods_tones[i].length(), 0.05)
	if same:
		return
	_goods_tones = now
	var all: Dictionary = SetLibrary.light(id, plan).probes
	_goods.light(func(p: Vector3) -> Array[Vector3]: return (all["in"] as SetProbes).read(p, now, swap))
	if _goods_up.count() > 0:
		_goods_up.light(func(p: Vector3) -> Array[Vector3]: return (all.get("up_in", all["in"]) as SetProbes).read(p, now, swap))


func _exit_tree() -> void:
	if is_queued_for_deletion():
		_take_floors(true)  # (what was asked for must be fetched)
	if _grid != null and is_queued_for_deletion():
		_grid.clear_walls(self)
		for s: Array in _spills:
			_grid.remove(s[0])
	if id != "" and is_queued_for_deletion():
		SetLibrary.use(id, plan, -1)


## Again after Iso3D.origin has moved.
func place() -> void:
	position = Iso3D.at(cell) - Vector3(0.5, 0.0, 0.5)


## A cell of the set's json -> the cell in the world, and back.
func to_world(c: Vector2i) -> Vector2i:
	return cell + (Vector2i(c.y, c.x) if swap else c)


func to_set(c: Vector2i) -> Vector2i:
	var q := c - cell
	return Vector2i(q.y, q.x) if swap else q


## A place in the set's own space (x, height, z) -> 3D world.
func spot(p: Vector3) -> Vector3:
	return transform * p


func value(key: String) -> Variant:
	return SetLibrary.of_plan(id, plan, key)


func door() -> Vector2i:
	var d: Array = SetLibrary.info(id)[plan].door
	return to_world(Vector2i(d[0], d[1]))


func inside() -> Vector2i:
	var d: Array = SetLibrary.info(id)[plan].inside
	return to_world(Vector2i(d[0], d[1]))


## The street cell in front of the door.
func outside() -> Vector2i:
	return door() * 2 - inside()


func storey() -> float:
	return SetLibrary.info(id).get("storey", 2.14)


## Where the walls end and the roof begins.
func eave() -> float:
	return storey() * maxi(1, int(SetLibrary.info(id).get("stories", 1)))


## How much higher than the ground outside its floors lie.
func raised() -> float:
	return float(SetLibrary.info(id).get("raised", 0.1))


## Steps of its own before the street door ("steps" in its json: [how far out from the edge of the door's cell, height over the street], straight
## lines between; "steps_wide": half their width). Both cells they join -> this node.
static var _steps := {}


func _take_steps() -> void:
	if SetLibrary.info(id).has("steps"):
		_steps[door()] = self
		_steps[outside()] = self


## How much higher than `base` (the height between the floors of two cells) somebody stands at `place` (in cells) who is on a set's steps.
## `cell`: where the walker is, or where the last step came from.
static func step_up(cell: Vector2i, place: Vector2, base: float) -> float:
	if _steps.is_empty():
		return 0.0
	var node: Variant = _steps.get(cell)
	if node == null:
		node = _steps.get(Vector2i(place.floor()))
	return (node as SetNode)._on_steps(place) - base if node != null and is_instance_valid(node) and (node as SetNode)._by_steps(place) else 0.0


func _far(place: Vector2) -> Vector2:  # x: out from the edge of the door's cell; y: to the side of the door's middle
	var way := Vector2(outside() - door())
	var d := place - (Vector2(door()) + Vector2(0.5, 0.5) + way * 0.5)
	return Vector2(d.dot(way), absf(d.dot(Vector2(way.y, way.x))))


func _by_steps(place: Vector2) -> bool:
	var d := _far(place)
	return d.x > -0.5 and (d.x > 0.0 or d.y < 0.5)  # (on the terrace beside them the floor alone counts)


func _on_steps(place: Vector2) -> float:
	var d := _far(place)
	var rows: Array = SetLibrary.info(id)["steps"]
	var wide := float(SetLibrary.info(id).get("steps_wide", 0.5))
	var high := float(rows[-1][1])
	if d.x <= float(rows[0][0]):
		high = float(rows[0][1])
	else:
		for i in range(1, rows.size()):
			if d.x < float(rows[i][0]):
				high = lerpf(rows[i - 1][1], rows[i][1], (d.x - float(rows[i - 1][0])) / (float(rows[i][0]) - float(rows[i - 1][0])))
				break
	return high * (1.0 - smoothstep(wide - 0.05, wide + 0.12, d.y))


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and not _rim_job.is_empty():
		WorkerThreadPool.wait_for_task_completion(_rim_job[1])
	if what == NOTIFICATION_PREDELETE:
		for c: Vector2i in _steps.keys():
			if _steps[c] == self:
				_steps.erase(c)


## As KitHouse: a finished set has all its rooms at once.
func prepare() -> void:
	pass


func prepared() -> bool:
	return true


## What walkers need, floor by floor, in world cells: {solid: [cell], furniture: [{tag, cell, size, way}], stairs: [{cells, foot, landing}]}.
func floors() -> Array:
	const WAYS := {"S": Vector2i(0, 1), "N": Vector2i(0, -1), "E": Vector2i(1, 0), "W": Vector2i(-1, 0)}
	var out: Array = []
	var rows: Array = value("solid")
	for i in (SetLibrary.info(id)[plan].floors as Array).size():
		var f: Dictionary = SetLibrary.info(id)[plan].floors[i]
		var one := {"solid": [], "furniture": [], "stairs": []}
		var own: Array = f.get("solid", rows)  # an upper floor with walls of its own
		for z in own.size():
			for x in String(own[z]).length():
				var rim: bool = z == 0 or x == 0 or z == own.size() - 1 or x == String(own[z]).length() - 1
				if String(own[z])[x] == "#" and (i == 0 or rim or f.has("solid")):
					one.solid.append(to_world(Vector2i(x, z)))
		for t: Dictionary in f.furniture:
			var way: Vector2i = WAYS[t.get("facing", "S")]
			var big := Vector2i(t.size[0], t.size[1])
			one.furniture.append({"tag": t.tag, "cell": to_world(Vector2i(t.cell[0], t.cell[1])), "size": Vector2i(big.y, big.x) if swap else big,
				"way": Vector2i(way.y, way.x) if swap else way})
			if t.has("at"):  # stands off the middle of its cells
				var real := Vector2(t.at[0], t.at[1]) - Vector2(0.5, 0.5)
				one.furniture[-1]["at"] = Vector2(cell) + (Vector2(real.y, real.x) if swap else real)
		if f.get("stairs") is Dictionary:
			var t: Dictionary = f.stairs
			one.stairs.append({"cells": (t.cells as Array).map(func(c: Array) -> Vector2i: return to_world(Vector2i(c[0], c[1]))),
				"foot": to_world(Vector2i(t.foot[0], t.foot[1])), "landing": to_world(Vector2i(t.landing[0], t.landing[1]))})
		out.append(one)
	return out


func probes() -> SetProbes:
	var all: Dictionary = SetLibrary.light(id, plan).probes
	return all.get("up_in" if state == "up_in" else "in", all.get("in"))


## The light in the air at a place of the 3D world, from +x, -x, +y, -y, +z, -z. tones: SetProbes.read.
func air(p: Vector3, tones: Array[Vector3]) -> Array[Vector3]:
	return probes().read(transform.affine_inverse() * p, tones, swap)


## 1 = this part is off in that state, 0 = it shows.
static func goal(part: String, in_state: String) -> float:
	var off := false
	if part.begins_with("up_in_"):
		off = in_state != "up_in"
	elif part.begins_with("in_"):
		off = in_state != "in"
	elif part.begins_with("front"):
		off = in_state == "in"  # upstairs the walls of the ground floor carry the rooms
	elif part.begins_with("roof"):
		off = in_state != "closed"
	elif part.begins_with("up_"):
		off = in_state != "closed"
	return 1.0 if off else 0.0


func _goal(part: String) -> float:
	return 1.0 if shelled and state == "closed" else goal(part, state)


## Another house stands here while it is closed (DesertShell).
func in_shell(clay: bool) -> void:
	shelled = true
	for n: String in _parts:
		_gone[n] = _goal(n)
	in_desert(clay)
	step(0.0)


## Walls, floor stones and roofs of the desert, by their surface alone (DesertShell.material).
func in_desert(clay := true) -> void:
	for n: String in _parts:
		var m := DesertShell.material(id, plan, swap, n, clay, skin)
		if m != null:
			(_parts[n] as MeshInstance3D).material_override = m


## Other walls and another roof (HomeCoat).
func in_coat(style: String) -> void:
	for n: String in _parts:
		var m := HomeCoat.material(style, id, plan, swap, n)
		if m != null:
			(_parts[n] as MeshInstance3D).material_override = m


## Its grey stone takes the hue of sandstone (DesertCastle).
func in_sandstone() -> void:
	for n: String in _parts:
		var m := DesertCastle.stone(id, plan, swap, n)
		if m != null:
			(_parts[n] as MeshInstance3D).material_override = m


func open(to: String) -> void:
	if to == state:
		return
	state = to
	for n: String in _parts:
		_wait[n] = ROW_AFTER * int(n.substr(5, 1)) if n.begins_with("roof_") else 0.0


## Turns the leaf of the street door on its hinge: 0 = shut, 1 = wide open.
func swing(share: float) -> void:
	for n: String in ["front_door", "in_street_door"]:
		if not _parts.has(n):
			continue
		var mi: MeshInstance3D = _parts[n]
		var box := mi.mesh.get_aabb()
		var hinge := Vector3(box.position.x, 0.0, box.get_center().z)
		var way := -1.0 if n == "in_street_door" else 1.0  # always into the room
		mi.transform = Transform3D(Basis.IDENTITY, hinge) * Transform3D(Basis(Vector3.UP, deg_to_rad(95.0) * share * way), Vector3.ZERO) * Transform3D(Basis.IDENTITY, -hinge)


## Still dissolving?
func busy() -> bool:
	for n: String in _parts:
		if not is_equal_approx(_gone[n], _goal(n)):
			return true
	return false


func gone(part: String) -> float:
	return _gone.get(part, 1.0)


func part_node(part: String) -> MeshInstance3D:
	return _parts.get(part)


func _process(delta: float) -> void:
	if by_itself:
		step(delta)


## `b`: the building this set stands for.
func want_rim(b: Dictionary) -> void:
	if not KitHouse.rim_ready(b):
		return
	SetLibrary.ask(KitHouse.own_arrays(b))
	var job := [b, -1, null]
	job[1] = WorkerThreadPool.add_task(func() -> void: job[2] = KitHouse.rim_made(b))
	_rim_job = job


func _take_rim() -> void:
	if _rim_job.is_empty() or not WorkerThreadPool.is_task_completed(_rim_job[1]) or not SetLibrary.came(KitHouse.own_arrays(_rim_job[0])):
		return
	WorkerThreadPool.wait_for_task_completion(_rim_job[1])
	SetLibrary.hold(KitHouse.own_arrays(_rim_job[0]))
	_rim = KitHouse.rim_node(_rim_job[0], _rim_job[2])
	_rim_job = []
	if _rim != null:
		_rim.transform = transform.affine_inverse() * _rim.transform
		add_child(_rim)


func step(delta: float) -> void:
	_clock += delta
	_take_rim()
	_take_floors()
	if _rim != null:
		_rim.visible = hole > 0.01 and state == "closed"
	for g: String in fire:
		var by_hour := maxf(lamps, BY_DAY) if _always.get(g, false) else lamps
		fire[g] = _tone.get(g, Vector3.ZERO) * by_hour * float(strength[g]) * burning(g)
	for n: String in _parts:
		var mi: MeshInstance3D = _parts[n]
		var to := _goal(n)
		if _gone[n] != to:
			_wait[n] = maxf(0.0, _wait[n] - delta)
			if _wait[n] <= 0.0:
				_gone[n] = move_toward(_gone[n], to, delta / OPENS_IN)
		mi.visible = _gone[n] < 0.999
		if _shade.has(n):
			var alone: bool = state == "closed" and _gone[n] == 0.0 and Quality3D.step < FULL_SHADE
			if _shade[n].visible != alone or mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON and alone:
				_shade[n].visible = alone
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if alone else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if mi.visible:
			mi.set_instance_shader_parameter("dissolve", maxf(_gone[n], veil))
			mi.set_instance_shader_parameter("hole", hole)
			mi.set_instance_shader_parameter("fire_a", fire.A)
			mi.set_instance_shader_parameter("fire_b", fire.B * (1.0 - veil / VEILED))
			mi.set_instance_shader_parameter("fire_c", fire.C)
	_light_goods()
	if _grid != null:
		for s: Array in _spills:
			_grid.tint(s[0], (s[1] as Color) * (lamps * float(strength.B) * burning("B")))
			_grid.burn(s[0], burning("B"))  # (behind glass strength and radius go alike)
	for f: Array in _fx:
		var on: bool = state == f[2] and not (shelled and state == "closed")
		var power := 1.0
		if f[1] != "":
			power = (fire[f[1]] as Vector3).length() / maxf((_tone.get(f[1], Vector3.ONE) as Vector3).length(), 0.001)
		Fx3D.shine(f[0], power * (1.0 - veil / VEILED) * (beside_hole((f[0] as Node3D).global_position, hole, hero) if f[2] == "closed" and hole > 0.0 and is_inside_tree() else 1.0) if on else 0.0)


## How much of a chimney's smoke is left: none where the hole round the hero (set_lit.gdshader) has taken the chimney.
static func beside_hole(mouth: Vector3, hole_: float, hero_: Vector3) -> float:
	if hole_ <= 0.0 or not hero_.is_finite():
		return 1.0
	var far := ScreenSieve.on_screen(mouth - hero_ - Vector3.UP * 0.9).length()
	return 1.0 - minf(hole_, 1.0) * float(far < HOLE_R)


## How strong the fires of one group burn now, about 1 (FireLight). Flames of Fx3D follow it.
func burning(group: String) -> float:
	return FireLight.at(_clock, _seed + float({"A": 0.0, "B": 31.0, "C": 57.0}[group]), group == "A")


## Flames, smoke and dust stand upright for the camera, so what holds them undoes the swap.
func _make_fx() -> void:
	var holder := Node3D.new()
	holder.name = "Fx"
	holder.basis = basis.inverse()  # (undoes the swap, and still moves with the set)
	add_child(holder)
	var storey: float = SetLibrary.info(id).storey if SetLibrary.info(id).has("storey") else 99.0
	for f: Dictionary in value("fx"):
		var p := Vector3(f.at[0], f.at[1], f.at[2])
		var node := Fx3D.make(f.kind, basis * p, float(f.get("size", 1.0)))
		holder.add_child(node)
		var by := Vector2(minf(p.x, float(SetLibrary.info(id).size[0]) - p.x), minf(p.z, float(SetLibrary.info(id).size[1]) - p.z))
		Fx3D.along(node, basis * (Vector3.BACK if by.x < by.y else Vector3.RIGHT))  # (a hearth lies along the wall that is nearest)
		var group := {"flame": "A", "embers": "A", "sparks": "A", "candle": "B", "moths": "B"}
		_fx.append([node, group.get(f.kind, ""), "closed" if f.kind == "chimney_smoke" else ("up_in" if p.y > storey else "in")])


## The walls that stop live light, as rectangles in units: the outer walls 0.3 thick, open at the door.
func walls() -> Array[Rect2]:
	var out: Array[Rect2] = []
	var d: Dictionary = SetLibrary.info(id)
	var w: float = d.size[0]
	var h: float = d.size[1]
	var gate: Array = d[plan].door
	var flat: Array[Rect2] = [Rect2(0, 0, 0.3, h), Rect2(w - 0.3, 0, 0.3, h)]
	for z: float in [0.0, h - 0.3]:
		if (z == 0.0) == (int(gate[1]) == 0):
			flat.append(Rect2(0, z, gate[0], 0.3))
			flat.append(Rect2(gate[0] + 1.0, z, w - gate[0] - 1.0, 0.3))
		else:
			flat.append(Rect2(0, z, w, 0.3))
	for r in flat:
		var q := Rect2(r.position.y, r.position.x, r.size.y, r.size.x) if swap else r
		out.append(Rect2(q.position + Vector2(position.x, position.z), q.size))
	return out


## Door and window light on the street: puts this set's spills and walls into the grid.
func join(grid: LightGrid) -> void:
	grid.set_walls(self, walls())
	for s: Dictionary in ([] if shelled else value("spills")):
		var p := spot(Vector3(s.at[0], s.at[1], s.at[2]))
		var c := Color.html(String(s.colour)).srgb_to_linear() * float(s.power)
		_spills.append([grid.add(Vector2(p.x, p.z), c, float(s.reach)), c])
	_grid = grid


func _read_fires() -> void:
	var best := {}
	for l: Dictionary in value("lamps"):
		var g: String = l.group
		_always[g] = _always.get(g, false) or bool(l.get("always", false))
		if float(l.power) > float(best.get(g, 0.0)):
			best[g] = float(l.power)
			var c := Color.html(String(l.colour)).srgb_to_linear()
			_tone[g] = Vector3(c.r, c.g, c.b) * 3.0 / (c.r + c.g + c.b)  # the bake kept the mean of the three
