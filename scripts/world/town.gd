class_name Town
extends RefCounted
## Procedurally lays out a town (the home town at the origin, or a village elsewhere),
## in the way real medieval towns grew:
##  - Main roads come in from the countryside and meet at a market square (with a well
##    and a few stalls), the heart of the town. They wander a little (1-tile jogs), and
##    leave the town at "exits" where the world's roads carry on.
##  - Lanes branch off the main roads.
##  - Buildings stand on narrow plots fronting the streets, doors toward the street, set
##    back one tile, with a garden behind. Civic buildings (bank, shops, guilds, healer)
##    take the plots on and nearest the square; the smithy and carpenter's yard sit out
##    toward the edge on a main road; houses fill the rest.
##  - Fields with crops lie outside the houses, along the roads.
##
## Pure data: the WorldGenerator asks it what each cell is, WorldMap draws the buildings
## and props, and Main spawns the NPCs it lists.

enum Kind { NONE, ROAD, PLAZA, YARD, BUILDING, CLEARING, GARDEN, FIELD, PROP, FLOOR, PASTURE }

var bounds: Rect2i  # the town proper
var clearing: Rect2i  # bounds plus an open margin around the town
var plaza: Rect2i  # the market square
var spawn_cell: Vector2i
var buildings: Array[Dictionary] = []
var npc_specs: Array[Dictionary] = []
var props: Array[Dictionary] = []  # {cell, kind}: well, stalls, fences, crops...
var exits: Array[Dictionary] = []  # {cell, dir}: where main roads leave the town
var gates: Array[Vector2i] = []  # gatehouse cells in the town wall (empty: no wall)
var wall_rect := Rect2i()  # the wall ring (its cells lie on this rect's border)
## Wings of L- and U-shaped houses, barns, farmhouses and stables: drawn like buildings
## but solid (no inside) and not shops or homes. Same dictionary shape as `buildings`.
var outbuildings: Array[Dictionary] = []
var animals: Array[Dictionary] = []  # {kind: cow | sheep | horse | chicken, area: Rect2i}
var town_name := "Home"

var _kinds: Dictionary = {}  # Vector2i -> Kind
var _runs: Array[Dictionary] = []  # straight stretches of street that plots can front onto
var _rng := RandomNumberGenerator.new()


func _init(world_seed: int, cfg: Dictionary, place_at: Vector2i = Vector2i.ZERO, salt: Variant = "town") -> void:
	_rng.seed = hash([world_seed, salt])
	var lay: Dictionary = cfg.get("layout", {})
	var radius := int(lay.get("radius", 26))
	bounds_radius_hint = radius
	var margin := int(cfg.get("clearing_margin", 8))
	var arms := int(lay.get("arms", 4))
	var main_w := int(lay.get("main_width", 3))
	var lane_w := int(lay.get("lane_width", 2))
	var sq := int(lay.get("square_half", 6))

	# 1. The market square, corners trimmed so it isn't a perfect box.
	plaza = Rect2i(Vector2i(-sq, -sq), Vector2i(sq * 2 + 1, sq * 2 + 1))
	for y in range(plaza.position.y, plaza.end.y):
		for x in range(plaza.position.x, plaza.end.x):
			var corner := mini(x - plaza.position.x, plaza.end.x - 1 - x) + mini(y - plaza.position.y, plaza.end.y - 1 - y)
			if corner >= 1:
				_kinds[Vector2i(x, y)] = Kind.PLAZA
	_add_prop(Vector2i.ZERO, "well", true)
	spawn_cell = Vector2i(3, 3)
	# The square's edges are streets too: plots face onto it.
	_runs.append({"axis": "x", "band": plaza.position.y, "width": plaza.size.y, "from": plaza.position.x + 2, "to": plaza.end.x - 2, "square": true})
	_runs.append({"axis": "y", "band": plaza.position.x, "width": plaza.size.x, "from": plaza.position.y + 2, "to": plaza.end.y - 2, "square": true})

	# 2. Main roads out of the square, wandering a little, to the edge of the clearing.
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	_shuffle(dirs)
	dirs = dirs.slice(0, clampi(arms, 2, 4))
	for d in dirs:
		_main_road(d, sq, radius + margin, main_w, lane_w, radius)

	# 3. Market stalls around the well.
	for off: Vector2i in [Vector2i(-3, -3), Vector2i(4, -3), Vector2i(-3, 4), Vector2i(-4, 0)]:
		if _rng.randf() < 0.8:
			_add_prop(off, "stall", true)

	# 4. Buildings: civic ones nearest the square, workshops out on the main roads,
	#    houses wherever there's frontage left.
	var roles: Dictionary = cfg.get("npc_roles", {})
	var names: Array = cfg.get("names", ["Townsperson"])
	_names_f = cfg.get("names_f", names)
	var outer_ids: Array = lay.get("edge_buildings", ["blacksmith", "carpenter"])
	for spec: Dictionary in cfg.get("buildings", []):
		var size := Vector2i(int(spec["size"][0]), int(spec["size"][1]))
		var b := {}
		# Every shop must make it in: if no plot fits, try a slightly smaller footprint,
		# and finally anywhere along the streets.
		for shrink in 3:
			var s := Vector2i(maxi(4, size.x - shrink), maxi(4, size.y - shrink))
			b = _place_on_street(s, spec, radius, "outer" if outer_ids.has(spec["id"]) else "center")
			if b.is_empty():
				b = _place_on_street(s, spec, radius, "any")
			if not b.is_empty():
				break
		if b.is_empty():
			push_warning("Town: no plot for %s" % spec["id"])
			continue
		for role: String in spec.get("npcs", []):
			_add_npc(role, b, roles, names, _rng)

	var house_cfg: Dictionary = cfg.get("house", {})
	var residents: Array = house_cfg.get("residents", [1, 2])
	var sizes: Array = house_cfg.get("sizes", [[3, 3], [3, 4], [4, 3]])
	var walls: Array = house_cfg.get("walls", ["plaster"])
	var roofs: Array = house_cfg.get("roofs", ["thatch"])
	var want := int(house_cfg.get("count", 14))
	var tries := 0
	var made := 0
	while made < want and tries < want * 3:
		tries += 1
		var s: Array = sizes[_rng.randi_range(0, sizes.size() - 1)]
		var spec := {
			"id": "house", "name": "House", "stories": 1 if _rng.randf() < 0.92 else 2, "sign": "",
			"walls": walls[_rng.randi_range(0, walls.size() - 1)],
			"roof": roofs[_rng.randi_range(0, roofs.size() - 1)],
		}
		var b := _place_on_street(Vector2i(int(s[0]), int(s[1])), spec, radius, "any")
		if b.is_empty():
			continue
		made += 1
		_add_wings(b, float(house_cfg.get("wing_chance", 0.0)))
		for _r in _rng.randi_range(int(residents[0]), int(residents[1])):
			_add_npc("resident", b, roles, names, _rng)

	# 5. The town's extent; a wall with gates round it (the home town), farmland outside:
	#    pastures with animals, farmsteads, stables by a gate, and fields of crops.
	bounds = Rect2i(Vector2i(-radius, -radius), Vector2i(radius * 2 + 1, radius * 2 + 1))
	clearing = bounds.grow(margin)
	var walled := bool(cfg.get("walls", false))
	var wall_out := radius + 4
	if walled:
		_add_walls(radius)
		for r in _wall_shape:
			wall_out = maxi(wall_out, ceili(r))
	var farm: Dictionary = cfg.get("farmland", {})
	if not farm.is_empty():
		_add_farmland(farm, wall_out + 2 if walled else radius, margin, roles, names)
	_add_fields(int(lay.get("fields", 6)), wall_out + 4 if walled else radius - 4, margin)
	_finish_outline(radius, margin)

	_add_town_lights()

	# Guards start at the square's corners, not on the hero's spawn cell.
	var corners: Array[Vector2i] = [plaza.position + Vector2i(2, 2), plaza.end - Vector2i(3, 3),
		Vector2i(plaza.position.x + 2, plaza.end.y - 3), Vector2i(plaza.end.x - 3, plaza.position.y + 2)]
	for g in int(cfg.get("guards", 2)):
		_add_npc("guard", {"name": "Market Square", "door_front": corners[g % corners.size()]}, roles, names, _rng)

	_join_fences()
	if place_at != Vector2i.ZERO:
		_shift(place_at)
	for spec in npc_specs:
		spec["area"] = clearing if spec["role"] == "farmer" else bounds  # farmers work the fields outside
		if spec["role"] == "guard" and wall_rect.has_area():
			spec["area"] = wall_rect.grow(-1)  # guards walk out to the gates
	_assign_routines()


# --- Streets ----------------------------------------------------------------------------

## A main road from the square's edge out to `length`, `width` wide, jogging sideways a
## tile now and then; lanes branch off it inside the town.
func _main_road(d: Vector2i, sq: int, length: int, width: int, lane_w: int, radius: int) -> void:
	var side := Vector2i(absi(d.y), absi(d.x))  # perpendicular (always +x or +y, so offsets are coordinates)
	var offset := -width / 2
	var run_start := sq
	var next_jog := _rng.randi_range(6, 10)
	var next_lane := _rng.randi_range(5, 8)
	var axis := "x" if d.x != 0 else "y"
	for step in range(sq - 1, length + 1):
		if step == next_jog and step < length - 4:
			var new_off := offset + (1 if _rng.randf() < 0.5 else -1)
			new_off = clampi(new_off, -width / 2 - 2, -width / 2 + 2)
			_close_run(axis, d, run_start, step - 1, offset, width, false)
			# Paint the overlap so the road stays continuous through the jog.
			for k in range(mini(offset, new_off), maxi(offset, new_off) + width):
				_set_road(d * step + side * k)
			offset = new_off
			run_start = step + 1
			next_jog = step + _rng.randi_range(6, 11)
		for k in range(offset, offset + width):
			_set_road(d * step + side * k)
		if step == next_lane and step < radius - 6:
			for s in [-1, 1]:
				if _rng.randf() < 0.75:
					_lane(d * step, side * s, offset if s < 0 else offset + width - 1, lane_w, radius)
			next_lane = step + _rng.randi_range(9, 14)
	_close_run(axis, d, run_start, length, offset, width, false)
	exits.append({"cell": d * length + side * (offset + width / 2), "dir": d})


## A lane leaving the main road sideways at `at`.
func _lane(at: Vector2i, dir: Vector2i, edge: int, width: int, radius: int) -> void:
	var along := Vector2i(absi(dir.y), absi(dir.x))  # direction of the main road
	var length := _rng.randi_range(7, 13)
	var start := at + dir * (edge * (dir.x + dir.y) + 1)  # first cell beyond the main road
	var cells: Array[Vector2i] = []
	for i in length:
		for k in width:
			var c := start + dir * i + along * k
			if Vector2(c).length() > radius - 2 or plaza.grow(1).has_point(c):
				break
			cells.append(c)
	if cells.size() < width * 4:
		return
	for c in cells:
		_set_road(c)
	# Record it as a run so houses can front onto it.
	var axis := "x" if dir.x != 0 else "y"
	var lo := start + along * 0
	var hi := cells[cells.size() - 1]
	if axis == "x":
		_runs.append({"axis": "x", "band": start.y, "width": width, "from": mini(lo.x, hi.x), "to": maxi(lo.x, hi.x), "square": false})
	else:
		_runs.append({"axis": "y", "band": start.x, "width": width, "from": mini(lo.y, hi.y), "to": maxi(lo.y, hi.y), "square": false})


func _close_run(axis: String, d: Vector2i, from_step: int, to_step: int, offset: int, width: int, _sq: bool) -> void:
	if to_step - from_step < 3:
		return
	var dsign := d.x + d.y
	var a := from_step * dsign
	var b := to_step * dsign
	_runs.append({"axis": axis, "band": offset, "width": width, "from": mini(a, b), "to": maxi(a, b), "square": false})


func _set_road(c: Vector2i) -> void:
	if int(_kinds.get(c, Kind.NONE)) != Kind.PLAZA:
		_kinds[c] = Kind.ROAD


# --- Plots ------------------------------------------------------------------------------

## Finds a plot fronting a street for a building of `size`: "center" prefers plots near
## the square, "outer" near the edge on a main road, "any" anywhere. Places it with its
## door toward the street and a garden behind. Returns the building or {}.
func _place_on_street(size: Vector2i, spec: Dictionary, radius: int, prefer: String) -> Dictionary:
	if not spec.has("design") and not spec.has("no_design"):
		var dz := BuildingDesigns.pick(String(spec.get("id", "")), _rng)
		if not dz.is_empty():
			spec = spec.duplicate()
			spec["design"] = dz
	var candidates: Array[Dictionary] = []
	for run in _runs:
		if prefer == "outer" and run["square"]:
			continue
		for t in range(int(run["from"]), int(run["to"]) + 1):
			for s in [-1, 1]:
				var sz := BuildingDesigns.size_on(spec["design"], String(run["axis"])) if spec.has("design") else size
				var c := _plot(run, t, s, sz)
				if c.is_empty():
					continue
				if spec.has("design") and not BuildingDesigns.has_facing(String(spec["design"]["id"]), String(c["side"])):
					continue  # no baked exterior for that facing
				var dist := Vector2(c["rect"].get_center()).length()
				if dist > radius - 1:
					continue
				if not Rect2i(Vector2i(-radius, -radius), Vector2i(radius * 2 + 1, radius * 2 + 1)).encloses(c["rect"]):
					continue  # big buildings must stay inside the town
				var score := dist
				if prefer == "outer":
					score = -dist
				elif prefer == "any":
					score = _rng.randf() * 100.0
				c["score"] = score + (0.0 if run["square"] or prefer != "center" else 6.0)
				candidates.append(c)
	if candidates.is_empty():
		if spec.has("design"):  # the design doesn't fit anywhere: build it the old way
			var plain := spec.duplicate()
			plain.erase("design")
			plain["no_design"] = true
			return _place_on_street(size, plain, radius, prefer)
		return {}
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] < b["score"])
	var pick: Dictionary = candidates[0] if prefer != "any" else candidates[_rng.randi_range(0, mini(4, candidates.size() - 1))]
	var b := _build(pick["rect"], pick["door"], pick["front"], pick["side"], spec)
	_garden(pick["rect"], pick["back"])
	return b


## The plot for a building of `size` beside a run at position `t`, on side `s` (-1 before
## the street's band, +1 after it), set back one tile. {} if it doesn't fit.
func _plot(run: Dictionary, t: int, s: int, size: Vector2i) -> Dictionary:
	var band := int(run["band"])
	var w := int(run["width"])
	var rect: Rect2i
	var door: Vector2i
	var front: Vector2i
	var side := ""
	var back := Vector2i.ZERO
	if run["axis"] == "x":
		var x0 := t - size.x / 2
		if s < 0:
			rect = Rect2i(Vector2i(x0, band - 1 - size.y), size)
			door = Vector2i(t, rect.end.y - 1)
			front = door + Vector2i(0, 1)
			side = "+y"
			back = Vector2i(0, -1)
		else:
			rect = Rect2i(Vector2i(x0, band + w + 1), size)
			door = Vector2i(t, rect.position.y)
			front = door - Vector2i(0, 1)
			side = "-y"
			back = Vector2i(0, 1)
	else:
		var y0 := t - size.y / 2
		if s < 0:
			rect = Rect2i(Vector2i(band - 1 - size.x, y0), size)
			door = Vector2i(rect.end.x - 1, t)
			front = door + Vector2i(1, 0)
			side = "+x"
			back = Vector2i(-1, 0)
		else:
			rect = Rect2i(Vector2i(band + w + 1, y0), size)
			door = Vector2i(rect.position.x, t)
			front = door - Vector2i(1, 0)
			side = "-x"
			back = Vector2i(1, 0)
	var ring := rect.grow(1)
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			var k := int(_kinds.get(Vector2i(x, y), Kind.NONE))
			if k != Kind.NONE and k != Kind.GARDEN:
				return {}
	return {"rect": rect, "door": door, "front": front, "side": side, "back": back}


func _build(rect: Rect2i, door: Vector2i, front: Vector2i, side: String, spec: Dictionary) -> Dictionary:
	var dz: Dictionary = spec.get("design", {})
	if not dz.is_empty():  # a baked design: its door sits where its grid says, mid front wall
		door = BuildingDesigns.to_world(rect, side, int(dz["w"]) / 2, 0)
		front = door + BuildingDesigns.normal(side)
	# Walls round the edge, a walkable floor inside, and an open doorway (UO style: people
	# walk in, and the shopkeeper stays inside).
	var interior := rect.grow(-1)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			_kinds[c] = Kind.FLOOR if interior.has_point(c) else Kind.BUILDING
	_kinds[door] = Kind.FLOOR
	if int(_kinds.get(front, Kind.NONE)) == Kind.NONE:
		_kinds[front] = Kind.YARD
	var b := {
		"id": spec.get("id", "house"),
		"name": spec.get("name", "House"),
		"rect": rect,
		"door": door,
		"door_front": front,
		"door_side": side,
		"walls": spec.get("walls", "plaster"),
		"roof": spec.get("roof", "red"),
		"stories": int(spec.get("stories", 1)),
		"sign": spec.get("sign", ""),
		"roof_style": spec.get("roof_style", ["gable", "hip", "gable", "jetty"][_rng.randi_range(0, 3)]),
		"chimney": bool(spec.get("chimney", _rng.randf() < 0.5)),
		"awning": bool(spec.get("awning", false)),
		"tower": bool(spec.get("tower", false)),
		"interior": interior,
		# Where customers stand: just inside the doorway.
		"inside": door + (door - front),
	}
	buildings.append(b)
	if not dz.is_empty():
		b["design"] = String(dz["id"])
		b["stories"] = int(dz.get("storeys", 1))
		b["walls"] = {"timber": "plaster", "ochre": "plaster", "plaster": "plaster", "stone": "stone", "wood": "wood"}.get(String(dz.get("walls", "plaster")), "plaster")
		b["roof"] = String(dz.get("roof", "red"))
		b["chimney"] = not (dz.get("chimneys", []) as Array).is_empty()
		_furnish_design(b, dz, rect, side)
	elif String(b["id"]) == "tavern":
		_furnish_tavern(b)
	else:
		_furnish(b)
	if int(b["stories"]) >= 2 and interior.get_area() >= 4:
		_add_prop(Upstairs.stairs(b, 0), "stairs", false)  # up to the next floor
	return b


## A garden behind the building (away from the street), fenced along its far edge.
func _garden(rect: Rect2i, back: Vector2i) -> void:
	var depth := _rng.randi_range(2, 3)
	var cells: Array[Vector2i] = []
	var far_edge: Array[Vector2i] = []
	for i in range(1, depth + 1):
		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				var base := Vector2i(x, y)
				# Only the row of building cells on the back side, pushed out by i.
				var on_back := (back.x != 0 and x == (rect.position.x if back.x < 0 else rect.end.x - 1)) \
					or (back.y != 0 and y == (rect.position.y if back.y < 0 else rect.end.y - 1))
				if not on_back:
					continue
				var c := base + back * i
				if int(_kinds.get(c, Kind.NONE)) != Kind.NONE:
					return
				cells.append(c)
				if i == depth:
					far_edge.append(c)
	for c in cells:
		_kinds[c] = Kind.GARDEN
	for c in far_edge:
		props.append({"cell": c, "kind": "fence"})
	for c in cells:
		if not far_edge.has(c) and _rng.randf() < 0.5:
			props.append({"cell": c, "kind": "crop"})


## Fields of crops just outside the houses, beside the roads.
func _add_fields(count: int, inner: int, margin: int) -> void:
	for i in count * 3:
		if count <= 0:
			return
		var ang := _rng.randf() * TAU
		var dist := inner + _rng.randf() * maxf(2.0, margin - (inner - bounds.end.x) - 2)
		var size := Vector2i(_rng.randi_range(4, 7), _rng.randi_range(3, 5))
		var c := Vector2i((Vector2.RIGHT.rotated(ang) * dist).round())
		var rect := Rect2i(c - size / 2, size)
		var ok := true
		for y in range(rect.position.y - 1, rect.end.y + 1):
			for x in range(rect.position.x - 1, rect.end.x + 1):
				if int(_kinds.get(Vector2i(x, y), Kind.NONE)) != Kind.NONE or not clearing.grow(-1).has_point(Vector2i(x, y)):
					ok = false
		if not ok:
			continue
		var crop := _pick_crop()
		var rows_y := _rng.randf() < 0.5
		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				_kinds[Vector2i(x, y)] = Kind.FIELD
				field_cells[Vector2i(x, y)] = [crop, rows_y, posmod(x * 7 + y * 3, 2)]
		count -= 1


func _add_prop(c: Vector2i, kind: String, blocking: bool) -> void:
	props.append({"cell": c, "kind": kind})
	if blocking:
		_kinds[c] = Kind.PROP


func _shuffle(arr: Array) -> void:
	for i in range(arr.size() - 1, 0, -1):
		var j := _rng.randi_range(0, i)
		var tmp: Variant = arr[i]
		arr[i] = arr[j]
		arr[j] = tmp


## Moves the whole layout so its centre sits at `origin` (used for villages).
func _shift(origin: Vector2i) -> void:
	bounds.position += origin
	clearing.position += origin
	_shape_center += Vector2(origin)
	plaza.position += origin
	spawn_cell += origin
	var moved: Dictionary = {}
	for c: Vector2i in _kinds:
		moved[c + origin] = _kinds[c]
	_kinds = moved
	var fields_moved: Dictionary = {}
	for c: Vector2i in field_cells:
		fields_moved[c + origin] = field_cells[c]
	field_cells = fields_moved
	for b in buildings:
		b["rect"] = Rect2i((b["rect"] as Rect2i).position + origin, (b["rect"] as Rect2i).size)
		b["door"] = (b["door"] as Vector2i) + origin
		b["door_front"] = (b["door_front"] as Vector2i) + origin
		if b.has("interior"):
			b["interior"] = Rect2i((b["interior"] as Rect2i).position + origin, (b["interior"] as Rect2i).size)
			b["inside"] = (b["inside"] as Vector2i) + origin
	for p in props:
		p["cell"] = (p["cell"] as Vector2i) + origin
	for e in exits:
		e["cell"] = (e["cell"] as Vector2i) + origin
	for i in gates.size():
		gates[i] += origin
	wall_rect.position += origin
	for ob in outbuildings:
		ob["rect"] = Rect2i((ob["rect"] as Rect2i).position + origin, (ob["rect"] as Rect2i).size)
		ob["door"] = (ob["door"] as Vector2i) + origin
		ob["door_front"] = (ob["door_front"] as Vector2i) + origin
	for a in animals:
		a["area"] = Rect2i((a["area"] as Rect2i).position + origin, (a["area"] as Rect2i).size)
	for spec in npc_specs:
		spec["home"] = (spec["home"] as Vector2i) + origin
		spec["inside"] = (spec["inside"] as Vector2i) + origin
		if spec.has("stay_in"):
			spec["stay_in"] = Rect2i((spec["stay_in"] as Rect2i).position + origin, (spec["stay_in"] as Rect2i).size)


## True for any cell in the town or its surrounding clearing.
func contains(cell: Vector2i) -> bool:
	return clearing.has_point(cell) and edge_distance(cell) >= 0.0


func kind_at(cell: Vector2i) -> int:
	if not contains(cell):
		return Kind.NONE
	return _kinds.get(cell, Kind.CLEARING)


## A road cell of the town's own streets, even out past its cleared land (the main roads
## run on to the exits).
func is_street(cell: Vector2i) -> bool:
	return int(_kinds.get(cell, Kind.NONE)) == Kind.ROAD


func building_named(id: String) -> Dictionary:
	for b in buildings:
		if b["id"] == id:
			return b
	for b in outbuildings:  # the Stables outside the gate
		if b["id"] == id:
			return b
	return {}


var _names_f: Array = []


func _add_npc(role: String, home: Dictionary, roles: Dictionary, names: Array, rng: RandomNumberGenerator) -> void:
	var r: Dictionary = roles.get(role, {})
	var body: Array = r.get("body", ["clothes", "male_head1"])
	var options: Array = r.get("body_options", [])
	if not options.is_empty():
		body = options[rng.randi_range(0, options.size() - 1)]
	var weapon: String = r.get("weapon", "")
	# Voxel townsfolk: each role has a few rolled looks (men even, women odd) dressed for the job.
	var look := String(r.get("look", role))
	if HeroSprites.has_layer("npc_%s_0" % look):
		var k := rng.randi_range(0, 3)
		body = ["npc_%s_%d" % [look, k]]
		weapon = ""
		if k % 2 == 1 and not _names_f.is_empty():
			names = _names_f
	var person: String = names[rng.randi_range(0, names.size() - 1)] if not names.is_empty() else "Townsperson"
	var title: String = r.get("title", "")
	var wander: Variant = r.get("wander", 4)
	var spec := {
		"role": role,
		"name": person if title == "" else "%s the %s" % [person, title],
		"body": body,
		"weapon": weapon,
		"home": home["door_front"],
		"workplace": home["name"],
		"inside": home.get("inside", home["door_front"]),
		"wander": -1 if String(str(wander)) == "town" else int(wander),
	}
	# Shopkeepers work inside their building: they stay on its floor, near the counter.
	var interior: Rect2i = home.get("interior", Rect2i())
	if bool(r.get("indoors", false)) and interior.has_area():
		var inside: Vector2i = home["inside"]
		# Somewhere on the free floor near the counter (not on the furniture).
		var spot := inside
		var choices: Array[Vector2i] = []
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var c := inside + Vector2i(dx, dy)
				if c != inside and interior.has_point(c) and int(_kinds.get(c, Kind.NONE)) == Kind.FLOOR:
					choices.append(c)
		if not choices.is_empty():
			spot = choices[rng.randi_range(0, choices.size() - 1)]
		spec["home"] = spot
		spec["stay_in"] = interior
		spec["wander"] = mini(int(spec["wander"]) if int(spec["wander"]) > 0 else 3, 3)
	npc_specs.append(spec)


# --- Interiors ---------------------------------------------------------------------

## What stands inside each kind of building (placeholder furniture), most important first.
const FURNITURE := {
	"blacksmith": ["forge", "anvil", "tool_rack", "ingot_pile", "barrel", "grindstone"],
	"bank": ["counter", "strongbox", "strongbox", "bookshelf", "chest"],
	"general_store": ["counter", "shelf", "shelf", "crates", "barrel", "sacks"],
	"provisioner": ["counter", "barrel", "sacks", "barrel", "table", "crates"],
	"carpenter": ["workbench", "lumber", "tool_rack", "sawhorse", "barrel"],
	"bowyer": ["workbench", "bow_rack", "lumber", "target", "barrel"],
	"tailor": ["loom", "cloth_bolts", "table", "shelf", "spinning_wheel"],
	"healer": ["bed", "bed", "table", "herbs", "cauldron"],
	"warriors_guild": ["weapon_rack", "dummy", "armor_stand", "dummy", "table"],
	"mages_guild": ["bookshelf", "bookshelf", "cauldron", "orb", "table"],
	"rangers_guild": ["target", "bow_rack", "table", "barrel", "target"],
	"house": ["bed", "table", "hearth", "chest"],
	"tavern": ["counter", "barrel", "hearth", "table", "table", "barrel", "table", "shelf"],
}


## Furniture along the back and side walls of a building's floor, keeping the doorway,
## the spot just inside it and a way through clear. Pieces are blocking props.
func _furnish(b: Dictionary) -> void:
	var list: Array = FURNITURE.get(b["id"], [])
	var interior: Rect2i = b["interior"]
	if list.is_empty() or not interior.has_area():
		return
	var out := (b["door_front"] as Vector2i) - (b["door"] as Vector2i)  # towards the street
	var across := Vector2i(absi(out.y), absi(out.x))
	var inside: Vector2i = b["inside"]
	var back: Array[Vector2i] = []
	var sides: Array[Vector2i] = []
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if not interior.has_point(c + out):
				continue  # the front row stays clear
			if maxi(absi(c.x - inside.x), absi(c.y - inside.y)) <= 1:
				continue
			if int(b.get("stories", 1)) >= 2 and (c == Upstairs.stairs(b, 0) or c == Upstairs.landing(b, 0)):
				continue  # the stairs, and the step off them
			if not interior.has_point(c - out):
				back.append(c)
			elif not interior.has_point(c + across) or not interior.has_point(c - across):
				sides.append(c)
	# Back wall first, from the middle outwards; then the side walls, back to front.
	var mid := Vector2(interior.get_center())
	back.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return Vector2(a).distance_to(mid) < Vector2(c).distance_to(mid))
	sides.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return a.x * out.x + a.y * out.y < c.x * out.x + c.y * out.y)
	var spots := back + sides
	# Small rooms keep most of their floor free.
	var most := mini(list.size(), maxi(1, interior.get_area() / 3))
	for i in mini(most, spots.size()):
		_add_prop(spots[i], String(list[i]), true)


## How far from the centre buildings may reach (set by _init; keeps wings in town).
var bounds_radius_hint := 30.0


## Wings for L- and U-shaped houses: smaller solid blocks against a side wall, flush with
## the back. One wing makes an L, two a U.
func _add_wings(b: Dictionary, chance: float) -> void:
	if _rng.randf() >= chance:
		return
	var rect: Rect2i = b["rect"]
	var out := (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
	var count := 2 if _rng.randf() < 0.35 else 1
	var sides := [-1, 1]
	_shuffle(sides)
	for s: int in sides.slice(0, count):
		var reach := _rng.randi_range(3, 4)  # how far the wing sticks out sideways
		var w: Rect2i
		if out.y != 0:
			var depth := maxi(3, rect.size.y - _rng.randi_range(1, 2))
			var x0 := rect.end.x if s > 0 else rect.position.x - reach
			var y0 := rect.position.y if out.y > 0 else rect.end.y - depth
			w = Rect2i(x0, y0, reach, depth)
		else:
			var depth := maxi(3, rect.size.x - _rng.randi_range(1, 2))
			var y0 := rect.end.y if s > 0 else rect.position.y - reach
			var x0 := rect.position.x if out.x > 0 else rect.end.x - depth
			w = Rect2i(x0, y0, depth, reach)
		var ok := true
		for y in range(w.position.y - 1, w.end.y + 1):
			for x in range(w.position.x - 1, w.end.x + 1):
				var c := Vector2i(x, y)
				var k := int(_kinds.get(c, Kind.NONE))
				if w.has_point(c):
					if k != Kind.NONE and k != Kind.GARDEN:
						ok = false
				elif not rect.has_point(c) and k != Kind.NONE and k != Kind.GARDEN and k != Kind.YARD:
					ok = false
		if not ok or maxi(maxi(absi(w.position.x), absi(w.end.x)), maxi(absi(w.position.y), absi(w.end.y))) > int(bounds_radius_hint):
			continue
		outbuildings.append(_solid_building(w, {"id": "wing", "name": "", "walls": b["walls"], "roof": b["roof"],
			"stories": 1, "roof_style": "gable", "chimney": false}, "-y"))


## A building with no inside (wings, barns, farmhouses, stables). Its door faces `side`.
func _solid_building(rect: Rect2i, spec: Dictionary, side: String) -> Dictionary:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			_kinds[Vector2i(x, y)] = Kind.BUILDING
	var door := Vector2i(rect.position.x + rect.size.x / 2, rect.end.y - 1)
	var front := door + Vector2i(0, 1)
	if side == "+x":
		door = Vector2i(rect.end.x - 1, rect.position.y + rect.size.y / 2)
		front = door + Vector2i(1, 0)
	elif side == "-y":
		door = Vector2i(rect.position.x + rect.size.x / 2, rect.position.y)
		front = door - Vector2i(0, 1)
	return {
		"id": spec.get("id", "barn"), "name": spec.get("name", ""), "rect": rect, "door": door,
		"door_front": front, "door_side": side, "walls": spec.get("walls", "wood"), "roof": spec.get("roof", "thatch"),
		"stories": int(spec.get("stories", 1)), "sign": spec.get("sign", ""),
		"roof_style": spec.get("roof_style", "gable"), "chimney": bool(spec.get("chimney", false)),
		"awning": false, "tower": false,
	}


# --- Natural outlines ---------------------------------------------------------------------
# The wall and the cleared land round the town follow organic outlines (a radius for each
# of BINS directions, smoothly lumpy) worked out from what the town really contains,
# instead of squares.

const BINS := 120

var _wall_shape := PackedFloat32Array()  # wall radius per direction (empty: no wall)
var _shape := PackedFloat32Array()  # outline of the cleared land, per direction
var _shape_center := Vector2.ZERO
var _feather := 22.0  # tiles over which the cleared land fades into the wild


static func _bin_of(v: Vector2) -> int:
	return floori((atan2(v.y, v.x) + PI) / TAU * BINS) % BINS


## A smooth lumpy ring value in 0..1 for a bin (three harmonics, random phases).
func _lumps(phases: Array, b: int) -> float:
	var a := TAU * (b + 0.5) / BINS
	return clampf(0.5 + 0.5 * (0.55 * sin(2.0 * a + phases[0]) + 0.3 * sin(3.0 * a + phases[1]) + 0.2 * sin(5.0 * a + phases[2])), 0.0, 1.0)


## Per direction: the furthest any of `kinds` reaches, widened and smoothed so it never
## shrinks below what is really there.
func _reach(kinds: Array, floor_r: float) -> PackedFloat32Array:
	var need := PackedFloat32Array()
	need.resize(BINS)
	need.fill(floor_r)
	for c: Vector2i in _kinds:
		if kinds.has(int(_kinds[c])):
			var v := Vector2(c)
			var b := _bin_of(v)
			need[b] = maxf(need[b], v.length() + 1.0)
	for p in props:  # (decorations count too, but never the road gaps)
		var v := Vector2(p["cell"] as Vector2i)
		var b := _bin_of(v)
		need[b] = maxf(need[b], v.length() + 1.0)
	var wide := PackedFloat32Array()
	wide.resize(BINS)
	for b in BINS:
		var m := 0.0
		for k in range(-4, 5):
			m = maxf(m, need[posmod(b + k, BINS)])
		wide[b] = m
	var out := PackedFloat32Array()
	out.resize(BINS)
	for b in BINS:
		var sum := 0.0
		for k in range(-2, 3):
			sum += wide[posmod(b + k, BINS)]
		out[b] = sum / 5.0
	return out


## Radius of an outline at a direction (linear between bins).
func _radius_at(shape: PackedFloat32Array, v: Vector2) -> float:
	var t := (atan2(v.y, v.x) + PI) / TAU * BINS - 0.5
	var b0 := floori(t)
	var f := t - b0
	return lerpf(shape[posmod(b0, BINS)], shape[posmod(b0 + 1, BINS)], f)


## How far inside the town's cleared land a cell is (negative: outside, by that many).
func edge_distance(cell: Vector2i) -> float:
	if _shape.is_empty():
		return 1.0e6 if clearing.has_point(cell) else -1.0e6
	var v := Vector2(cell) - _shape_center
	return _radius_at(_shape, v) - v.length()


## 0 outside, 1 well inside, between across the fringe where the cleared land fades into
## the surrounding wild.
func feather(cell: Vector2i) -> float:
	return clampf(edge_distance(cell) / _feather, 0.0, 1.0)


## The wall: straight runs along the grid round the buildings (a rectangle with corners cut
## back where nothing stands, so towns vary in shape but every stretch lines up), a tower at
## each corner and every few tiles, and a gatehouse wherever a main road passes through.
func _add_walls(radius: int) -> void:
	var keep := [Kind.BUILDING, Kind.FLOOR, Kind.GARDEN, Kind.PLAZA, Kind.PROP]
	var used: Array[Vector2i] = []
	for c: Vector2i in _kinds:
		if keep.has(int(_kinds[c])):
			used.append(c)
	for p in props:
		used.append(p["cell"] as Vector2i)
	var lo := Vector2i(-radius, -radius)
	var hi := Vector2i(radius, radius)
	if not used.is_empty():
		lo = used[0]
		hi = used[0]
		for c in used:
			lo = lo.min(c)
			hi = hi.max(c)
	lo -= Vector2i(3, 3)
	hi += Vector2i(3, 3)
	_wall_box = Rect2i(lo, hi - lo + Vector2i.ONE)
	_wall_notches.clear()
	for corner in 4:
		if _rng.randf() < 0.2:
			continue  # a square corner now and then
		var w := int(_wall_box.size.x * _rng.randf_range(0.2, 0.45))
		var h := int(_wall_box.size.y * _rng.randf_range(0.2, 0.45))
		while w >= 4 and h >= 4:
			var x0 := lo.x if corner % 2 == 0 else hi.x - w + 1
			var y0 := lo.y if corner < 2 else hi.y - h + 1
			var r := Rect2i(x0, y0, w, h)
			var clear := true
			for c in used:
				if r.grow(2).has_point(c):
					clear = false
					break
			if clear:
				_wall_notches.append(r)
				break
			w -= 1
			h -= 1
	# The wall is every inside cell with an outside cell among its eight neighbours.
	var wall: Dictionary = {}
	for y in range(lo.y, hi.y + 1):
		for x in range(lo.x, hi.x + 1):
			var c := Vector2i(x, y)
			if not _in_wall_box(c):
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
				if not _in_wall_box(c + d):
					wall[c] = true
					break
	var gate_set: Dictionary = {}
	for c: Vector2i in wall:
		if int(_kinds.get(c, Kind.NONE)) == Kind.ROAD:
			gate_set[c] = true
	wall_rect = _wall_box
	for g: Vector2i in gate_set:
		gates.append(g)
	# Per direction, how far the wall reaches (for the cleared land round it).
	_wall_shape = PackedFloat32Array()
	_wall_shape.resize(BINS)
	for c: Vector2i in wall:
		var b := _bin_of(Vector2(c))
		_wall_shape[b] = maxf(_wall_shape[b], Vector2(c).length())
	for b in BINS:
		if _wall_shape[b] <= 0.0:
			_wall_shape[b] = maxf(_wall_shape[posmod(b - 1, BINS)], _wall_shape[posmod(b + 1, BINS)])
	for c: Vector2i in wall:
		var run_x := wall.has(c + Vector2i(1, 0)) or wall.has(c - Vector2i(1, 0))
		var run_y := wall.has(c + Vector2i(0, 1)) or wall.has(c - Vector2i(0, 1))
		var axis := "x" if run_x and not run_y else ("y" if run_y and not run_x else "")
		if gate_set.has(c):
			props.append({"cell": c, "kind": "gate_" + (axis if axis != "" else "x")})
			continue
		var next_to_gate := false
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if gate_set.has(c + d):
				next_to_gate = true
		var kind := "wall_" + axis
		if next_to_gate:
			kind = "tower"
		elif axis == "":
			kind = "wall_tower"  # a corner
		elif posmod((c.x - lo.x) if axis == "x" else (c.y - lo.y), 9) == 0:
			kind = "wall_tower"
		_kinds[c] = Kind.PROP
		props.append({"cell": c, "kind": kind})


var _wall_box := Rect2i()  # (local) the wall's outer rectangle...
var _wall_notches: Array[Rect2i] = []  # ...less the corners cut back


func _in_wall_box(c: Vector2i) -> bool:
	if not _wall_box.has_point(c):
		return false
	for r in _wall_notches:
		if r.has_point(c):
			return false
	return true


## Once everything is placed: the outline of the cleared land, enclosing all of it, with
## a band of open commons beyond the wall and lumps so it never looks like a shape.
func _finish_outline(radius: int, margin: int) -> void:
	var phases := [_rng.randf() * TAU, _rng.randf() * TAU, _rng.randf() * TAU]
	var kinds := [Kind.BUILDING, Kind.FLOOR, Kind.GARDEN, Kind.PLAZA, Kind.PROP, Kind.FIELD, Kind.PASTURE]
	var reach := _reach(kinds, float(radius))
	_shape = PackedFloat32Array()
	_shape.resize(BINS)
	var pad := 7.0 if not _wall_shape.is_empty() else 5.0
	var lump := 7.0 if not _wall_shape.is_empty() else 3.0
	_feather = 22.0 if not _wall_shape.is_empty() else 12.0
	var lo := Vector2.ZERO
	var hi := Vector2.ZERO
	for b in BINS:
		var r := reach[b] + pad
		if not _wall_shape.is_empty():
			r = maxf(r, _wall_shape[b] + 16.0)
		_shape[b] = r + _lumps(phases, b) * lump + _feather  # everything lies in the fully cleared core; the fade is beyond it
		var a := TAU * (b + 0.5) / BINS - PI
		var p := Vector2(cos(a), sin(a)) * _shape[b]
		lo = Vector2(minf(lo.x, p.x), minf(lo.y, p.y))
		hi = Vector2(maxf(hi.x, p.x), maxf(hi.y, p.y))
	clearing = Rect2i(Vector2i(floori(lo.x) - 1, floori(lo.y) - 1), Vector2i(ceili(hi.x - lo.x) + 3, ceili(hi.y - lo.y) + 3))
	_shape_center = Vector2.ZERO


# --- Farmland --------------------------------------------------------------------------

## Pastures with animals (and a farmstead beside each), stables by a gate, outside the
## walls. `inner`: how far out from the centre farmland starts.
func _add_farmland(cfg: Dictionary, inner: int, margin: int, roles: Dictionary, names: Array) -> void:
	var outer := float(bounds.end.x + margin - 3)
	# Stables just outside a gate, beside the road, with a paddock of horses.
	var tries := 0
	var made := 0
	while made < int(cfg.get("stables", 0)) and tries < 60 and not exits.is_empty():
		tries += 1
		var e: Dictionary = exits[_rng.randi_range(0, exits.size() - 1)]
		var d: Vector2i = e["dir"]
		var across := Vector2i(absi(d.y), absi(d.x))
		var s := 1 if _rng.randf() < 0.5 else -1
		var base := d * (inner + 2 + _rng.randi_range(0, 4)) + across * s * 4
		var size := Vector2i(6, 4) if d.x == 0 else Vector2i(4, 6)
		var rect := Rect2i(base, size)
		if s < 0:
			rect.position -= Vector2i(size.x, 0) if across.x != 0 else Vector2i(0, size.y)
		var paddock := Rect2i(Vector2i.ZERO, size + Vector2i(1, 1))
		if s < 0:
			paddock.position = rect.position - (Vector2i(paddock.size.x, 0) if across.x != 0 else Vector2i(0, paddock.size.y))
		else:
			paddock.position = rect.position + (Vector2i(size.x, 0) if across.x != 0 else Vector2i(0, size.y))
		if not _free(rect.grow(1)) or not _free(paddock.grow(1)):
			continue
		outbuildings.append(_solid_building(rect, {"id": "stables", "name": "Stables", "walls": "wood", "roof": "thatch", "roof_style": "gable"}, "+y"))
		_pasture(paddock, "horse", _rng.randi_range(2, 3))
		made += 1
	# Farms: a fenced pasture with cattle or sheep, a farmhouse and a barn beside it.
	var farms := 0
	var attempts := 0
	while farms < int(cfg.get("farms", 0)) and attempts < 120:
		attempts += 1
		var ang := _rng.randf() * TAU
		var dist := inner + 6 + _rng.randf() * maxf(1.0, outer - inner - 14)
		var size := Vector2i(_rng.randi_range(7, 10), _rng.randi_range(5, 8))
		var c := Vector2i((Vector2.RIGHT.rotated(ang) * dist).round())
		var pasture := Rect2i(c - size / 2, size)
		var house := Rect2i(Vector2i(pasture.position.x, pasture.end.y + 2), Vector2i(5, 4))
		var barn := Rect2i(Vector2i(pasture.position.x + 7, pasture.end.y + 2), Vector2i(6, 5))
		if not _free(pasture.grow(1)) or not _free(house.grow(1)) or not _free(barn.grow(1)):
			continue
		_pasture(pasture, "cow" if _rng.randf() < 0.55 else "sheep", _rng.randi_range(3, 6))
		outbuildings.append(_solid_building(house, {"id": "farmhouse", "name": "", "walls": "plaster", "roof": "thatch", "roof_style": "gable", "chimney": true}, "+y"))
		outbuildings.append(_solid_building(barn, {"id": "barn", "name": "", "walls": "wood", "roof": "red", "roof_style": "gable"}, "+y"))
		# A few hens scratching about in the farmyard.
		var yard := Rect2i(Vector2i(house.end.x, house.position.y), Vector2i(2, house.size.y))
		if _free(yard):
			for i in 3:
				animals.append({"kind": "chicken", "area": yard})
		if roles.has("farmer"):
			_add_npc("farmer", {"name": "Farm", "door_front": house.position + Vector2i(2, house.size.y)}, roles, names, _rng)
		farms += 1


## True if every cell of `rect` is unclaimed land inside the clearing.
func _free(rect: Rect2i) -> bool:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			if int(_kinds.get(c, Kind.NONE)) != Kind.NONE or not clearing.grow(-1).has_point(c):
				return false
	return true


## A fenced pasture (a gap in the fence for a gate) with `count` animals of `kind`.
func _pasture(rect: Rect2i, kind: String, count: int) -> void:
	var gate := Vector2i(rect.position.x + rect.size.x / 2, rect.end.y - 1)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var edge := x == rect.position.x or x == rect.end.x - 1 or y == rect.position.y or y == rect.end.y - 1
			if edge and c != gate:
				_kinds[c] = Kind.PROP
				props.append({"cell": c, "kind": "fence"})
			else:
				_kinds[c] = Kind.PASTURE
	for i in count:
		animals.append({"kind": kind, "area": rect.grow(-1)})


# --- Getting in and out ----------------------------------------------------------------

## True when `c` is strictly inside the town wall (always false for an unwalled place).
func inside_walls(c: Vector2i) -> bool:
	if gates.is_empty() or _wall_shape.is_empty():
		return false
	var local := c - Vector2i(_shape_center.round())  # (the wall box is kept in the town's own coordinates)
	if not _in_wall_box(local):
		return false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
		if not _in_wall_box(local + d):
			return false  # on the wall itself
	return true


## Where to head first to get from `from` to `to` when the wall stands between them:
## the gate that makes the shortest trip (the hero knows its home town's gates). Returns
## `from` when no detour is needed.
func gate_waypoint(from: Vector2i, to: Vector2i) -> Vector2i:
	if gates.is_empty() or gates.has(from) or inside_walls(from) == inside_walls(to):
		return from
	var best := from
	var best_d := INF
	for g in gates:
		var d := Vector2(g - from).length() + Vector2(to - g).length()
		if d < best_d:
			best_d = d
			best = g
	return best


# --- The tavern: a bar, tables, booths and somewhere to sit ------------------------------------

## Lays out the tavern floor: a bar with stools along the back wall (a keg and the hearth at
## its ends), round tables with chairs and candles, high-backed booths along the side walls,
## and the front row and the way in left clear. Seats are recorded in b["seats"] as
## {cell, face} for patrons (and the hero) to sit at.
func _furnish_tavern(b: Dictionary) -> void:
	var interior: Rect2i = b["interior"]
	var out: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
	var across := Vector2i(absi(out.y), absi(out.x))
	var inside: Vector2i = b["inside"]
	var back0 := Vector2i(99999, 99999)
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if interior.has_point(c - out):
				continue
			if back0.x == 99999 or c.x * across.x + c.y * across.y < back0.x * across.x + back0.y * across.y:
				back0 = c
	var depth := interior.size.y if out.y != 0 else interior.size.x
	var width := interior.size.x if out.y != 0 else interior.size.y
	var door_l := (inside - back0).x * across.x + (inside - back0).y * across.y
	var at := func(d: int, l: int) -> Vector2i: return back0 + out * d + across * l
	var free := func(d: int, l: int) -> bool:
		var c: Vector2i = at.call(d, l)
		return interior.has_point(c) and c != inside and not (l == door_l and d >= 2) and d < depth - 1 \
			and int(_kinds.get(c, Kind.NONE)) == Kind.FLOOR
	var seats: Array = []
	# The bar along the back wall, a keg at one end and the hearth at the other.
	for l in width:
		if not free.call(0, l):
			continue
		var kind := "keg" if l == 0 else ("hearth" if l == width - 1 else "bar_counter")
		_add_prop(at.call(0, l), kind, true)
		if kind == "bar_counter" and free.call(1, l):
			_add_prop(at.call(1, l), "stool", false)
			seats.append({"cell": at.call(1, l), "face": at.call(0, l)})
	# Tables with chairs either side, and booths against the side walls.
	if depth >= 5:
		var row := 3
		for tl in [2, width - 3]:
			if tl <= 0 or tl >= width - 1 or not free.call(row, tl):
				continue
			_add_prop(at.call(row, tl), "round_table", true)
			for side in [-1, 1]:
				if free.call(row, tl + side):
					_add_prop(at.call(row, tl + side), "chair", false)
					seats.append({"cell": at.call(row, tl + side), "face": at.call(row, tl)})
		for l in [0, width - 1]:
			for d in range(2, depth - 1):
				if free.call(d, l):
					_add_prop(at.call(d, l), "booth", false)
					seats.append({"cell": at.call(d, l), "face": at.call(d, l + (1 if l == 0 else -1))})
	b["seats"] = seats
	# Lanterns either side of the door outside.
	for s in [-1, 1]:
		var c: Vector2i = (b["door_front"] as Vector2i) + across * s
		if int(_kinds.get(c, Kind.NONE)) in [Kind.NONE, Kind.YARD]:
			_add_prop(c, "lantern", true)


## Torches and braziers: at the corners of the square and beside some shop doors.
func _add_town_lights() -> void:
	for c: Vector2i in [plaza.position + Vector2i(1, 1), plaza.end - Vector2i(2, 2), Vector2i(plaza.position.x + 1, plaza.end.y - 2), Vector2i(plaza.end.x - 2, plaza.position.y + 1)]:
		var by_spawn := absi(c.x - spawn_cell.x) <= 2 and absi(c.y - spawn_cell.y) <= 2
		if int(_kinds.get(c, Kind.NONE)) == Kind.PLAZA and not by_spawn:  # keep the arrival spot clear
			_add_prop(c, "brazier", true)
	for b in buildings:
		if String(b["id"]) in ["house", "tavern"] or _rng.randf() > 0.6:
			continue
		var out: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
		var across := Vector2i(absi(out.y), absi(out.x))
		for s in [1, -1]:
			var c: Vector2i = (b["door_front"] as Vector2i) + across * s
			if int(_kinds.get(c, Kind.NONE)) in [Kind.NONE, Kind.YARD]:
				_add_prop(c, "torch", true)
				break


# --- What the townsfolk do all day --------------------------------------------------------------

## Gives each townsperson a routine (see Npc): errands to run, a home to go back to, fields to
## work, a beat to walk, or a seat at the tavern.
func _assign_routines() -> void:
	var errands: Array = []
	for b in buildings:
		if String(b["id"]) != "house" and b.has("inside"):
			errands.append(b["inside"])
	var c := plaza.get_center()
	for off: Vector2i in [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2), Vector2i(2, 2)]:
		errands.append(c + off)
	var crops: Array = []
	for p in props:
		if String(p["kind"]) == "crop":  # garden crops; field cells below
			crops.append(p["cell"])
	for fc: Vector2i in field_cells:
		if posmod(fc.x + fc.y, 3) == 0:
			crops.append(fc)
	var tavern := building_named("tavern")
	var seats: Array = tavern.get("seats", [])
	var beat: Array = [plaza.position + Vector2i(2, 2), plaza.end - Vector2i(3, 3)]
	for gt in gates:  # stand guard on the road just inside each gate (the gatehouse is in the wall)
		var rel := gt - c
		var inward := Vector2i(-signi(rel.x), 0) if absi(rel.x) >= absi(rel.y) else Vector2i(0, -signi(rel.y))
		var post := gt + inward * 4
		beat.append(post if int(_kinds.get(post, Kind.NONE)) == Kind.ROAD else gt)
	for b in buildings:
		if String(b["id"]) != "house" and _rng.randf() < 0.4:
			beat.append(b["door_front"])
	for spec in npc_specs:
		var r := {}
		match String(spec["role"]):
			"resident":
				var mine: Array = []
				for i in 4:
					if not errands.is_empty():
						mine.append(errands[_rng.randi_range(0, errands.size() - 1)])
				r = {"errands": mine, "inside": spec.get("inside", spec["home"])}
				if not seats.is_empty() and _rng.randf() < 0.6:
					r["evening_seats"] = seats
			"farmer":
				var home: Vector2i = spec["home"]
				var near := crops.duplicate()
				near.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return Vector2(a - home).length() < Vector2(b - home).length())
				r = {"fields": near.slice(0, 10), "inside": home}
			"guard":
				r = {"patrol": beat}
			"patron":
				r = {"seats": seats}
		if not r.is_empty():
			spec["routine"] = r


## Furniture and outdoor dressing from a baked design (BuildingDesigns), turned to face `side`.
## Upper floors' furniture goes in b["floor_props"] for Upstairs.
func _furnish_design(b: Dictionary, dz: Dictionary, rect: Rect2i, side: String) -> void:
	var interior: Rect2i = b["interior"]
	var floors: Array = dz.get("floors", [])
	var keep := {b["door"]: true, b["door_front"]: true, b["inside"]: true}
	if int(b["stories"]) >= 2:
		keep[Upstairs.stairs(b, 0)] = true
		keep[Upstairs.landing(b, 0)] = true
	if not floors.is_empty():
		for p: Dictionary in floors[0]:
			var c := BuildingDesigns.to_world(rect, side, int(p["x"]), int(p["y"]))
			if keep.has(c) or not interior.has_point(c) or int(_kinds.get(c, Kind.NONE)) != Kind.FLOOR:
				continue
			_add_prop(c, String(p["kind"]), bool(p.get("block", true)))
	for p: Dictionary in dz.get("outside", []):
		var c := BuildingDesigns.to_world(rect, side, int(p["x"]), int(p["y"]))
		var k := int(_kinds.get(c, Kind.NONE))
		if keep.has(c) or rect.has_point(c) or not (k == Kind.NONE or k == Kind.YARD):
			continue
		_add_prop(c, String(p["kind"]), bool(p.get("block", true)))
	var upper: Array = []
	for f in range(1, mini(floors.size(), int(b["stories"]))):
		var used := {Upstairs.stairs(b, f): true, Upstairs.stairs(b, f - 1): true, Upstairs.landing(b, f): true, Upstairs.landing(b, f - 1): true}
		for p: Dictionary in floors[f]:
			var c := BuildingDesigns.to_world(rect, side, int(p["x"]), int(p["y"]))
			if used.has(c) or not interior.has_point(c):
				continue
			upper.append({"floor": f, "world": c, "kind": String(p["kind"])})
	b["floor_props"] = upper


## Fences join up: each fence cell gets a post and a half-fence toward every neighbouring fence,
## so the runs connect and turn their corners (fencep/fencen = toward +/- x or y).
func _join_fences() -> void:
	if PropArt.sprite_for("fencep_x").is_empty():
		return
	var fence := {}
	for p in props:
		if String(p["kind"]) == "fence":
			fence[p["cell"]] = true
	var out: Array[Dictionary] = []
	for p in props:
		if String(p["kind"]) != "fence":
			out.append(p)
			continue
		var c: Vector2i = p["cell"]
		var joined := false
		for pair: Array in [[Vector2i(1, 0), "fencep_x"], [Vector2i(-1, 0), "fencen_x"], [Vector2i(0, 1), "fencep_y"], [Vector2i(0, -1), "fencen_y"]]:
			if fence.has(c + (pair[0] as Vector2i)):
				out.append({"cell": c, "kind": String(pair[1])})
				joined = true
		if not joined:
			out.append({"cell": c, "kind": "fence_post"})
	props = out


## Fields: cell -> [crop, rows along y, variant] (see TerrainArt.field_tile); one crop to a field.
var field_cells: Dictionary = {}
const CROP_WEIGHTS := [0.35, 0.2, 0.2, 0.15, 0.1]  # wheat, cabbage, greens, sprouts, fallow


func _pick_crop() -> int:
	var r := _rng.randf()
	for i in CROP_WEIGHTS.size():
		r -= CROP_WEIGHTS[i]
		if r <= 0.0:
			return i
	return 0
