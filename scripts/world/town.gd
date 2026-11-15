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

enum Kind { NONE, ROAD, PLAZA, YARD, BUILDING, CLEARING, GARDEN, FIELD, PROP, FLOOR }

var bounds: Rect2i  # the town proper
var clearing: Rect2i  # bounds plus an open margin around the town
var plaza: Rect2i  # the market square
var spawn_cell: Vector2i
var buildings: Array[Dictionary] = []
var npc_specs: Array[Dictionary] = []
var props: Array[Dictionary] = []  # {cell, kind}: well, stalls, fences, crops...
var exits: Array[Dictionary] = []  # {cell, dir}: where main roads leave the town
var town_name := "Home"

var _kinds: Dictionary = {}  # Vector2i -> Kind
var _runs: Array[Dictionary] = []  # straight stretches of street that plots can front onto
var _rng := RandomNumberGenerator.new()


func _init(world_seed: int, cfg: Dictionary, place_at: Vector2i = Vector2i.ZERO, salt: Variant = "town") -> void:
	_rng.seed = hash([world_seed, salt])
	var lay: Dictionary = cfg.get("layout", {})
	var radius := int(lay.get("radius", 26))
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
			"id": "house", "name": "House", "stories": 1 if _rng.randf() < 0.75 else 2, "sign": "",
			"walls": walls[_rng.randi_range(0, walls.size() - 1)],
			"roof": roofs[_rng.randi_range(0, roofs.size() - 1)],
		}
		var b := _place_on_street(Vector2i(int(s[0]), int(s[1])), spec, radius, "any")
		if b.is_empty():
			continue
		made += 1
		for _r in _rng.randi_range(int(residents[0]), int(residents[1])):
			_add_npc("resident", b, roles, names, _rng)

	# 5. The town's extent; fields outside the houses along the roads.
	bounds = Rect2i(Vector2i(-radius, -radius), Vector2i(radius * 2 + 1, radius * 2 + 1))
	clearing = bounds.grow(margin)
	_add_fields(int(lay.get("fields", 6)), radius, margin)

	# Guards start at the square's corners, not on the hero's spawn cell.
	var corners: Array[Vector2i] = [plaza.position + Vector2i(2, 2), plaza.end - Vector2i(3, 3),
		Vector2i(plaza.position.x + 2, plaza.end.y - 3), Vector2i(plaza.end.x - 3, plaza.position.y + 2)]
	for g in int(cfg.get("guards", 2)):
		_add_npc("guard", {"name": "Market Square", "door_front": corners[g % corners.size()]}, roles, names, _rng)

	if place_at != Vector2i.ZERO:
		_shift(place_at)
	for spec in npc_specs:
		spec["area"] = bounds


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
	var candidates: Array[Dictionary] = []
	for run in _runs:
		if prefer == "outer" and run["square"]:
			continue
		for t in range(int(run["from"]), int(run["to"]) + 1):
			for s in [-1, 1]:
				var c := _plot(run, t, s, size)
				if c.is_empty():
					continue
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
func _add_fields(count: int, radius: int, margin: int) -> void:
	for i in count * 3:
		if count <= 0:
			return
		var ang := _rng.randf() * TAU
		var dist := radius - 4 + _rng.randf() * (margin + 2)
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
		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				_kinds[Vector2i(x, y)] = Kind.FIELD
				if (y - rect.position.y) % 2 == 0:
					props.append({"cell": Vector2i(x, y), "kind": "crop"})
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
	plaza.position += origin
	spawn_cell += origin
	var moved: Dictionary = {}
	for c: Vector2i in _kinds:
		moved[c + origin] = _kinds[c]
	_kinds = moved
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
	for spec in npc_specs:
		spec["home"] = (spec["home"] as Vector2i) + origin
		if spec.has("stay_in"):
			spec["stay_in"] = Rect2i((spec["stay_in"] as Rect2i).position + origin, (spec["stay_in"] as Rect2i).size)


## True for any cell in the town or its surrounding clearing.
func contains(cell: Vector2i) -> bool:
	return clearing.has_point(cell)


func kind_at(cell: Vector2i) -> int:
	if not clearing.has_point(cell):
		return Kind.NONE
	return _kinds.get(cell, Kind.CLEARING)


func building_named(id: String) -> Dictionary:
	for b in buildings:
		if b["id"] == id:
			return b
	return {}


func _add_npc(role: String, home: Dictionary, roles: Dictionary, names: Array, rng: RandomNumberGenerator) -> void:
	var r: Dictionary = roles.get(role, {})
	var body: Array = r.get("body", ["clothes", "male_head1"])
	var options: Array = r.get("body_options", [])
	if not options.is_empty():
		body = options[rng.randi_range(0, options.size() - 1)]
	var person: String = names[rng.randi_range(0, names.size() - 1)] if not names.is_empty() else "Townsperson"
	var title: String = r.get("title", "")
	var wander: Variant = r.get("wander", 4)
	var spec := {
		"role": role,
		"name": person if title == "" else "%s the %s" % [person, title],
		"body": body,
		"weapon": r.get("weapon", ""),
		"home": home["door_front"],
		"workplace": home["name"],
		"wander": -1 if String(str(wander)) == "town" else int(wander),
	}
	# Shopkeepers work inside their building: they stay on its floor, near the counter.
	var interior: Rect2i = home.get("interior", Rect2i())
	if bool(r.get("indoors", false)) and interior.has_area():
		var inside: Vector2i = home["inside"]
		var spot := Vector2i(clampi(inside.x + rng.randi_range(-1, 1), interior.position.x, interior.end.x - 1),
			clampi(inside.y + rng.randi_range(-1, 1), interior.position.y, interior.end.y - 1))
		if spot == inside:
			spot = Vector2i(clampi(inside.x + 1, interior.position.x, interior.end.x - 1), clampi(inside.y + 1, interior.position.y, interior.end.y - 1))
		spec["home"] = spot
		spec["stay_in"] = interior
		spec["wander"] = mini(int(spec["wander"]) if int(spec["wander"]) > 0 else 3, 3)
	npc_specs.append(spec)
