class_name SetNode
extends Node3D
## One finished building in the 3D world: its parts, its stored light, its fires, and how it opens for the hero
## (docs/plans/world_rebuild/GUIDE.md 3.4, 3.5). Call step(delta) every frame, or leave `by_itself` on.

const SWAP := Basis(Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(1, 0, 0))
const OPENS_IN := 0.45  # seconds for a part to dissolve
const ROW_AFTER := 0.05  # the roof goes row by row, from the front eave to the ridge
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

var _parts := {}  # name -> MeshInstance3D
var _gone := {}  # name -> how far dissolved, 0 to 1
var _wait := {}  # name -> seconds before it moves
var _tone := {}  # group -> colour with a mean of 1
var _flicker := {}
var _always := {}
var _fx: Array = []  # [node, group or "", the state it shows in]
var _clock := 0.0
var _seed := 0.0
var _grid: LightGrid
var _spills: Array = []  # [number in the grid, colour]


## `side`: where the street is, S, E, N or W. `at`: the cell at the north-west corner of the building.
func setup(set_id: String, side: String, at: Vector2i, random_seed := 0) -> void:
	id = set_id
	plan = SetLibrary.plan_of(side)
	swap = SetLibrary.swapped(side)
	cell = at
	_seed = float(random_seed % 997) * 1.7
	var s: Array = SetLibrary.info(id).size
	size = Vector2i(s[1], s[0]) if swap else Vector2i(s[0], s[1])
	basis = SWAP if swap else Basis.IDENTITY
	place()
	_read_fires()
	for p in SetLibrary.parts(id, plan):
		var mi := MeshInstance3D.new()
		mi.name = p.name
		mi.mesh = p.mesh
		mi.material_override = SetLibrary.material(id, plan, swap, p.name)
		add_child(mi)
		_parts[p.name] = mi
		_gone[p.name] = goal(p.name, state)
		_wait[p.name] = 0.0
	SetLibrary.use(id, plan, 1)
	_make_fx()
	step(0.0)


func _exit_tree() -> void:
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


func probes() -> SetProbes:
	var all: Dictionary = SetLibrary.light(id, plan).probes
	return all.get("up_in" if state == "up_in" else "in", all.get("in"))


## 1 = this part is off in that state, 0 = it shows.
static func goal(part: String, in_state: String) -> float:
	var off := false
	if part.begins_with("up_in_"):
		off = in_state != "up_in"
	elif part.begins_with("in_"):
		off = in_state != "in"
	elif part.begins_with("roof") or part.begins_with("front"):
		off = in_state != "closed"
	elif part.begins_with("up_"):
		off = in_state != "closed"
	return 1.0 if off else 0.0


func open(to: String) -> void:
	if to == state:
		return
	state = to
	for n: String in _parts:
		_wait[n] = ROW_AFTER * int(n.substr(5, 1)) if n.begins_with("roof_") else 0.0


## Still dissolving?
func busy() -> bool:
	for n: String in _parts:
		if not is_equal_approx(_gone[n], goal(n, state)):
			return true
	return false


func gone(part: String) -> float:
	return _gone.get(part, 1.0)


func part_node(part: String) -> MeshInstance3D:
	return _parts.get(part)


func _process(delta: float) -> void:
	if by_itself:
		step(delta)


func step(delta: float) -> void:
	_clock += delta
	for g: String in fire:
		var by_hour := maxf(lamps, BY_DAY) if _always.get(g, false) else lamps
		fire[g] = _tone.get(g, Vector3.ZERO) * by_hour * float(strength[g]) * (1.0 + wobble(g) * float(_flicker.get(g, 0.0)))
	for n: String in _parts:
		var mi: MeshInstance3D = _parts[n]
		var to := goal(n, state)
		if _gone[n] != to:
			_wait[n] = maxf(0.0, _wait[n] - delta)
			if _wait[n] <= 0.0:
				_gone[n] = move_toward(_gone[n], to, delta / OPENS_IN)
		mi.visible = _gone[n] < 0.999
		if mi.visible:
			mi.set_instance_shader_parameter("dissolve", _gone[n])
			mi.set_instance_shader_parameter("fire_a", fire.A)
			mi.set_instance_shader_parameter("fire_b", fire.B)
			mi.set_instance_shader_parameter("fire_c", fire.C)
	if _grid != null:
		for s: Array in _spills:
			_grid.tint(s[0], (s[1] as Color) * (lamps * (1.0 + wobble("B") * 0.05)))
	for f: Array in _fx:
		var on: bool = state == f[2]
		var power := 1.0
		if f[1] != "":
			power = (fire[f[1]] as Vector3).length() / maxf((_tone.get(f[1], Vector3.ONE) as Vector3).length(), 0.001)
		Fx3D.shine(f[0], power if on else 0.0)


## The noise of a fire, -1 to 1: three sines that never fall together. Flames of Fx3D use the same.
func wobble(group: String) -> float:
	var t := _clock + _seed + float({"A": 0.0, "B": 31.0, "C": 57.0}[group])
	return (sin(t * TAU * 1.7) + sin(t * TAU * 4.3 + 1.3) * 0.7 + sin(t * TAU * 9.1 + 4.1) * 0.4) / 2.1


## Flames, smoke and dust stand upright for the camera, so they hang beside the set and not in it, where it may be swapped.
func _make_fx() -> void:
	var holder := Node3D.new()
	holder.name = "Fx"
	holder.top_level = true
	add_child(holder)
	var storey: float = SetLibrary.info(id).storey if SetLibrary.info(id).has("storey") else 99.0
	for f: Dictionary in value("fx"):
		var p := Vector3(f.at[0], f.at[1], f.at[2])
		var node := Fx3D.make(f.kind, spot(p), float(f.get("size", 1.0)))
		holder.add_child(node)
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
	for s: Dictionary in value("spills"):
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
			_flicker[g] = float(l.get("flicker", 0.05))
			var c := Color.html(String(l.colour)).srgb_to_linear()
			_tone[g] = Vector3(c.r, c.g, c.b) * 3.0 / (c.r + c.g + c.b)  # the bake kept the mean of the three
