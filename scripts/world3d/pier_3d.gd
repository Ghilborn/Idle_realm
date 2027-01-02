class_name Pier3D
extends Node3D
## A pier as the game has it (SettlementTown.piers()): boards on posts over the water, a rail, lanterns, and the moored boats. A stand-in
## (S3-32) out of things that are there already with --docks3d=0.
## Else it is the harbour's own pieces, ha_* (S5-08, tools/world3d/fine/docks.py, boats.py, quay.py): worn boards on capped posts with weed and barnacles
## at the water, rails near the land and slack ropes further out, ladders and mooring lines at the boats, goods in the corners, foam round the posts.

const WOOD := Color(0.50, 0.41, 0.31)
const POST := Color(0.36, 0.29, 0.22)
const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]
const BOATS := {"cog": ["st_fishing_boat", 1.0], "rowboat": ["st_boat", 1.0]}
const HARBOUR_BOATS := {"cog": ["ha_cog", 1.0, 0.44, 1.75], "rowboat": ["ha_rowboat", 1.0, FLOAT, 0.62]}  # the owner's earlier style: piece, size, how deep it lies, where its lines are made fast
const ON_DECK := [["st_barrel", 1.45, 0.62, 10.0, 0.80], ["st_barrel", 1.10, 0.80, 60.0, 0.80], ["st_crate", 1.95, 0.36, 24.0, 0.80], ["st_crates", -2.45, -0.30, 95.0, 0.62]]  # goods on the cog: piece, x, y, turn, size
const COG_DECK := 0.84
const QUAY := 16  # cells from the pier that a street at the water has a quay of cut stone
const GATE_LONG := 4.10  # units of ha_gate_beam
const LAMP_EVERY := 6  # cells along the pier
const DEEP := 1.1  # units that the posts go down
const FLOAT := 0.10  # units that a boat's keel lies under the water

const RAILS := 5  # cells from the land that have a wooden rail; ropes after them
const EDGE := 0.45  # of a cell: the posts stand here
const GOODS := ["st_crates", "st_barrel", "st_rope_bundle"]

static var _harbour := -1
static var _dark: Material

var boards := 0  # cells with a deck
var _boats: Array[Node3D] = []
var _low: Array[float] = []
var _berths: Array = []
var _lines := {}  # of a boat: [MultiMesh, number in it, its place]
var _t := 0.0


## Units over nought of the deck on a cell: where the game lets walkers stand (Walker._deck_px).
static func top(gen: WorldGenerator, c: Vector2i) -> float:
	return Iso3D.up_of_px(gen.surface_level(c) * Heights.level_px() + DockView.DECK_PX)


static func water() -> float:
	return -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px())


## Which sides of a cell have open water beside them: there the rail and the posts stand, but for the sides where boats lie.
static func open_sides(pier: Dictionary, cells: Dictionary, wet: Callable) -> Dictionary:
	var out := {}
	for c: Vector2i in cells:
		for d in SIDES:
			var n := c + d
			if cells.has(n) or not wet.call(n):
				continue
			var boat: bool = (pier.berths as Array).any(func(b: Dictionary) -> bool: return (b.rect as Rect2i).grow(1).has_point(n))
			out[[c, d]] = "boat" if boat else "rail"
	return out


static func cells_of(pier: Dictionary) -> Dictionary:
	var cells := {}
	for c: Vector2i in (pier.cells as Array) + (pier.get("landing", []) as Array):
		cells[c] = true
	return cells


static func _sides(world: WorldMap, pier: Dictionary) -> Dictionary:
	return open_sides(pier, cells_of(pier), func(n: Vector2i) -> bool: return world.view_tile(n) == WorldGenerator.Tile.WATER)


## Where its lanterns stand, on alternate sides: [cell, place on the ground (as cells count), units over nought].
static func lamps(world: WorldMap, pier: Dictionary) -> Array:
	var out := []
	var down := String(pier.axis) == "v"
	var sides := _sides(world, pier)
	for k: Array in sides:
		var c: Vector2i = k[0]
		var n := absi(c.y - pier.start.y) if down else absi(c.x - pier.start.x)
		var first: bool = (k[1].x + k[1].y) > 0
		if sides[k] == "rail" and (k[1].x != 0) == down and n % LAMP_EVERY == (1 if first else 1 + LAMP_EVERY / 2):
			out.append([c, Vector2(c) + Vector2(0.5, 0.5) + Vector2(k[1]) * 0.27, top(world.generator, c)])
	return out


## Which of its boats lies in the berth `rect`, or -1.
func berth_of(rect: Rect2i) -> int:
	for i in _berths.size():
		if (_berths[i].rect as Rect2i) == rect and i < _boats.size():
			return i
	return -1


## The hero takes a boat out (Boat3D), or brings it back, lying as he left it; its two lines go with it.
func cast_off(i: int, away: bool, yaw := NAN) -> void:
	_boats[i].visible = not away
	if not away and not is_nan(yaw):
		_boats[i].rotation.y = yaw
	for l: Array in _lines.get(i, []):
		(l[0] as MultiMesh).set_instance_transform(l[1], Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0, -9, 0)) if away else l[2])


func make(world: WorldMap, pier: Dictionary) -> void:
	name = "Pier"
	_berths = pier.berths
	add_to_group("piers_3d")
	var gen := world.generator
	var start: Vector2i = pier.start
	var cells := cells_of(pier)
	boards = cells.size()
	if harbour():
		_make_harbour(world, pier, cells)
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(start)
	var st := SwampKit.start()
	var down := String(pier.axis) == "v"  # it runs along y: the boards lie across it
	for c: Vector2i in cells:
		var at := Vector3(c.x - start.x, top(gen, c), c.y - start.y)
		for i in 4:
			var s := (i - 1.5) * 0.25
			var turn := Basis(Vector3.UP, PI * 0.5 if down else 0.0) * Basis.from_euler(Vector3(rng.randf_range(-0.012, 0.012), rng.randf_range(-0.02, 0.02), 0.0))
			SwampKit._box(st, Transform3D(turn, at + Vector3(0.0 if down else s, -0.04 - rng.randf() * 0.015, s if down else 0.0)), Vector3(0.235, 0.07, 1.02), WOOD, 11, 1.4, rng, 0.010)
	var sides := _sides(world, pier)
	for k: Array in sides:
		var c: Vector2i = k[0]
		var d := Vector3(k[1].x, 0, k[1].y)
		var along := Vector3(absf(d.z), 0, absf(d.x))
		var at := Vector3(c.x - start.x, top(gen, c), c.y - start.y) + d * 0.47
		SwampKit._beam(st, at - along * 0.5 + Vector3(0, -0.16, 0), at + along * 0.5 + Vector3(0, -0.16, 0), 0.13, POST, rng)
		var n := absi(c.x - start.x) if k[1].x == 0 else absi(c.y - start.y)
		var rail: bool = sides[k] == "rail"
		if n % 2 == 0:
			SwampKit._beam(st, at + Vector3(0, -DEEP, 0), at + Vector3(0, 0.62 if rail else 0.22, 0), 0.13, POST, rng)
		if rail:
			SwampKit._beam(st, at - along * 0.5 + Vector3(0, 0.56, 0), at + along * 0.5 + Vector3(0, 0.56, 0), 0.07, WOOD, rng)
	var deck := MeshInstance3D.new()
	deck.name = "Deck"
	deck.mesh = st.commit()
	deck.material_override = RockLayer.stuff()
	add_child(deck)
	_moor(pier)


func _moor(pier: Dictionary) -> void:
	var start: Vector2i = pier.start
	for b: Dictionary in pier.berths:
		var known := HARBOUR_BOATS if harbour() else BOATS
		var kind: Array = known.get(String(b.boat), known.rowboat)
		var deep: float = kind[2] if kind.size() > 2 else FLOAT
		var r: Rect2i = b.rect
		var mid := Vector2(r.position - start) + (Vector2(r.size) - Vector2.ONE) * 0.5
		var boat := PieceLayer.piece(kind[0], Vector3(mid.x, water() - deep, mid.y), 90.0 if r.size.y > r.size.x else 0.0, kind[1])
		if kind[0] == "ha_cog":
			for g: Array in ON_DECK:
				boat.add_child(PieceLayer.piece(g[0], Vector3(g[1], COG_DECK, g[2]), g[3], g[4]))
		add_child(boat)
		_boats.append(boat)
		_low.append(boat.position.y)


static func harbour() -> bool:
	if _harbour < 0:
		_harbour = int(not "--docks3d=0" in OS.get_cmdline_user_args())
	return _harbour == 1


## The open sides in one straight line: [[first cell, side, how many]].
static func _runs(sides: Dictionary) -> Array:
	var out := []
	for k: Array in sides:
		var along := Vector2i(absi(k[1].y), absi(k[1].x))
		if sides.has([k[0] - along, k[1]]):
			continue
		var n := 1
		while sides.has([k[0] + along * n, k[1]]):
			n += 1
		out.append([k[0], k[1], n])
	return out


func _make_harbour(world: WorldMap, pier: Dictionary, cells: Dictionary) -> void:
	SetLibrary.ask(["models_dock"])
	SetLibrary.hold(["models_dock"])
	var gen := world.generator
	var start: Vector2i = pier.start
	var down := String(pier.axis) == "v"
	var places := {}  # piece -> [places]
	var put := func(id: String, t: Transform3D) -> void:
		if not places.has(id):
			places[id] = []
		places[id].append(t)
	var ramp := _landfall(world, pier, put)
	for c: Vector2i in cells:
		if ramp.has(c):
			continue
		var h := absi(hash([c.x, c.y, 5]))
		put.call("ha_deck_a" if h % 2 == 0 else "ha_deck_b", Transform3D(Basis(Vector3.UP, (PI * 0.5 if down else 0.0) + PI * (h / 2 % 2)), Vector3(c.x - start.x, top(gen, c), c.y - start.y)))
	var sides := _sides(world, pier)
	var posts: Array[Vector3] = []
	for run: Array in _runs(sides):
		var c: Vector2i = run[0]
		var d := Vector3(run[1].x, 0, run[1].y)
		var along := Vector3(absf(d.z), 0, absf(d.x))
		var turn := Basis(Vector3.UP, atan2(-d.x, -d.z))
		var length := float(run[2])
		var spans := maxi(1, roundi(length / 2.0))
		var from := Vector3(c.x - start.x, top(gen, c), c.y - start.y) + d * EDGE - along * 0.5
		var gaps := {}  # where one steps down into a boat
		for b: Dictionary in pier.berths:
			var r: Rect2i = b.rect
			var mid := Vector3(r.position.x - start.x + (r.size.x - 1) * 0.5, 0, r.position.y - start.y + (r.size.y - 1) * 0.5)
			var t := (mid - from).dot(along)
			var far := (mid - from).dot(d)
			if t > 0.0 and t < length and far > 0.0 and far < 4.0:
				gaps[mini(int(t / length * spans), spans - 1)] = true
		for i in spans + 1:
			var at := from + along * clampf(length * i / spans, 0.05, length - 0.05)
			if not posts.any(func(p: Vector3) -> bool: return p.distance_to(at) < 0.3):
				posts.append(at)
			if i == spans:
				break
			var mid := from + along * length * (i + 0.5) / spans
			var wide := length / spans * 0.5
			put.call("ha_pier_beam", Transform3D(turn * Basis.from_scale(Vector3(wide, 1.0, 1.0)), mid))
			if gaps.has(i):
				put.call("ha_pier_ladder", Transform3D(turn, mid + d * 0.13))
				continue
			var out := absf((mid.z if down else mid.x))
			put.call("ha_pier_rail" if out < RAILS else "ha_pier_rope", Transform3D(turn * Basis.from_scale(Vector3(wide, 1.0, 1.0)), mid))
	for p in posts:
		put.call("ha_pier_post", Transform3D(Basis(Vector3.UP, PI * 0.5 * (hash(p) % 4)), p))
	_moor(pier)
	for i in (pier.berths as Array).size():  # a line from the bow and one from the stern to the posts that are nearest
		var r: Rect2i = pier.berths[i].rect
		var boat := _boats[i]
		var half: float = boat.get_aabb().size.x * 0.44
		for e: float in [-1.0, 1.0]:
			var q := boat.position + (Vector3(0, 0, e * half) if r.size.y > r.size.x else Vector3(e * half, 0, 0)) + Vector3(0, float(HARBOUR_BOATS.cog[3] if half > 2.0 else HARBOUR_BOATS.rowboat[3]), 0)
			var best := Vector3.INF
			for p in posts:
				if Vector2(p.x - q.x, p.z - q.z).length() < Vector2(best.x - q.x, best.z - q.z).length():
					best = p
			var a := best + Vector3(0, 0.54, 0)
			if best == Vector3.INF or a.distance_to(q) > 4.5:
				continue
			var x := (q - a) / 1.8
			var z := x.cross(Vector3.UP).normalized() * 0.8
			put.call("ha_pier_rope", Transform3D(Basis(x, Vector3.UP, z), (a + q) * 0.5 - Vector3(0, 0.555, 0)))
			_lines[i] = _lines.get(i, []) + [[null, places["ha_pier_rope"].size() - 1, places["ha_pier_rope"].back()]]
	var n := 0
	for c: Vector2i in cells:  # what stands in the corners
		var open := SIDES.filter(func(d: Vector2i) -> bool: return sides.has([c, d]))
		if open.size() != 2 or open[0] + open[1] == Vector2i.ZERO:
			continue
		var into := Vector2(open[0] + open[1])
		var id: String = GOODS[n % GOODS.size()]
		n += 1
		var at := Vector3(c.x - start.x - into.x * 0.02, top(gen, c), c.y - start.y - into.y * 0.02)
		add_child(PieceLayer.piece(id, at, 90.0 * (n % 4) + 8.0, 0.62 if id == "st_crates" else 0.8))
		if id == "st_barrel":
			add_child(PieceLayer.piece("st_crate", at + Vector3(-into.x * 0.1, 0, into.y * 0.42) * 1.0, 20.0, 0.8))
	for id: String in places:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Pieces3D.mesh_of(id)
		mm.instance_count = places[id].size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, places[id][i])
		if id == "ha_pier_rope":
			for list: Array in _lines.values():
				for l: Array in list:
					l[0] = mm
		var it := MultiMeshInstance3D.new()
		it.name = id
		it.multimesh = mm
		it.material_override = PieceLayer.skin("models_dock")
		add_child(it)
	_shade(cells, start)
	_foam(world, start, posts)


## Which way a pier goes out from the land.
static func out_of(pier: Dictionary) -> Vector2i:
	var c: Vector2i = (pier.cells as Array)[0] - pier.start
	return Vector2i(0, signi(c.y)) if String(pier.axis) == "v" else Vector2i(signi(c.x), 0)


## Where it meets the land: its boards come down a ramp onto the street or the grass, through a gate; a street that runs along the water has a quay of cut stone.
## -> the cells that the ramp covers.
func _landfall(world: WorldMap, pier: Dictionary, put: Callable) -> Dictionary:
	var gen := world.generator
	var start: Vector2i = pier.start
	var d := out_of(pier)
	var lat := Vector2i(-d.y, d.x)
	var turn := Basis(Vector3.UP, atan2(-d.y, d.x))  # the pieces' x goes out to sea
	var ramp := {}
	var lanes: Array[int] = []
	for c: Vector2i in pier.get("landing", []):
		var tile := world.view_tile(c - d)
		if tile == WorldGenerator.Tile.WATER or tile == WorldGenerator.Tile.WALL or tile == WorldGenerator.Tile.BUILDING:
			continue
		ramp[c] = true
		lanes.append((c.x - start.x) * lat.x + (c.y - start.y) * lat.y)
		put.call("ha_pier_ramp", Transform3D(turn, Vector3(c.x - start.x, top(gen, c), c.y - start.y)))
	if not lanes.is_empty():
		var lo := float(lanes.min()) - 0.56
		var hi := float(lanes.max()) + 0.56
		var up := Vector3(0, top(gen, start), 0)
		var side := Vector3(lat.x, 0, lat.y)
		for e: float in [lo, hi]:
			var into := side * (1.0 if e == lo else -1.0)
			var post := Transform3D(Basis(Vector3.UP, atan2(-into.x, -into.z)), up + side * e)
			put.call("ha_gate_post", post)
			put.call("ha_pier_rail", Transform3D(Basis(Vector3.UP, atan2(-d.y, d.x)) * Basis.from_scale(Vector3(0.25, 1.0, 1.0)), up + side * (e + into.dot(side) * 0.08) + Vector3(d.x, 0, d.y) * 0.28))
		var mid := up + side * (lo + hi) * 0.5
		put.call("ha_gate_beam", Transform3D(turn * Basis.from_scale(Vector3(1.0, 1.0, (hi - lo + 0.62) / GATE_LONG)), mid))
		put.call("ha_gate_sign", Transform3D(turn, mid))
	_quay(world, start, cells_of(pier), put)
	return ramp


## Cut stone along the paved cells that have the water beside them.
static func _quay(world: WorldMap, start: Vector2i, own: Dictionary, put: Callable) -> void:
	var gen := world.generator
	var edges := {}
	for y in range(-QUAY, QUAY + 1):
		for x in range(-QUAY, QUAY + 1):
			var c := start + Vector2i(x, y)
			if not _paved(world, c):
				continue
			for d in SIDES:
				if world.view_tile(c + d) == WorldGenerator.Tile.WATER and (not own.has(c) or own.has(c + d)):
					edges[[c, d]] = true
	for k: Array in edges:
		var c: Vector2i = k[0]
		var d := Vector3(k[1].x, 0, k[1].y)
		var at := Vector3(c.x - start.x, top(gen, c) - Iso3D.up_of_px(DockView.DECK_PX), c.y - start.y) + d * 0.5
		var h := absi(hash([c, k[1]]))
		put.call("ha_quay_b" if h % 4 == 0 else "ha_quay_a", Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), at))
		var along := Vector2i(absi(k[1].y), absi(k[1].x))
		for e in [-1, 1]:  # a corner stone where it does not go on straight
			if not edges.has([c + along * e, k[1]]):
				put.call("ha_quay_corner", Transform3D(Basis(Vector3.UP, PI * 0.5 * (h % 4)), at + Vector3(along.x, 0, along.y) * 0.5 * e))


static func _paved(world: WorldMap, c: Vector2i) -> bool:
	var town := TerrainArt.town_at(world.generator, c)
	if town == null:
		return false
	var k := town.kind_at(c)
	if k == SettlementTown.Kind.DOCK:
		return world.view_tile(c) != WorldGenerator.Tile.WATER
	return (k == SettlementTown.Kind.ROAD or k == SettlementTown.Kind.PLAZA) and TerrainArt.paving_grade(world.generator, c) >= 0


## The dark water under the boards.
func _shade(cells: Dictionary, start: Vector2i) -> void:
	if _dark == null:
		_dark = PieceLayer.spot().duplicate()
		_dark.render_priority = 1
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = PieceLayer.flat()
	mm.instance_count = cells.size()
	var i := 0
	for c: Vector2i in cells:
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(2.3, 1.0, 2.3)), Vector3(c.x - start.x + 0.15, water() + 0.008, c.y - start.y - 0.1)))
		i += 1
	var it := MultiMeshInstance3D.new()
	it.multimesh = mm
	it.material_override = _dark
	it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(it)


## White water round the posts that stand in it.
func _foam(world: WorldMap, start: Vector2i, posts: Array[Vector3]) -> void:
	var wet := posts.filter(func(p: Vector3) -> bool: return world.view_tile(start + Vector2i(roundi(p.x), roundi(p.z))) == WorldGenerator.Tile.WATER)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = StrandLayer.flat()
	mm.instance_count = wet.size()
	for i in wet.size():
		var p: Vector3 = wet[i]
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3(0.72, 1.0, 0.62)), Vector3(p.x, water() + 0.012, p.z)))
	var it := MultiMeshInstance3D.new()
	it.multimesh = mm
	it.material_override = StrandLayer.foam()
	it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(it)


func _process(delta: float) -> void:
	_t += delta
	for i in _boats.size():
		_boats[i].position.y = _low[i] + sin(_t * DockView.BOB_SPEED + i * 2.1) * 0.04
