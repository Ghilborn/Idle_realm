class_name Pier3D
extends Node3D
## A pier as the game has it (SettlementTown.piers()): boards on posts over the water, a rail, lanterns, and the moored boats. A stand-in
## (S3-32) out of things that are there already, until the harbour is made (S5-08): nobody walks on water till then.

const WOOD := Color(0.50, 0.41, 0.31)
const POST := Color(0.36, 0.29, 0.22)
const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]
const BOATS := {"cog": ["st_fishing_boat", 1.0], "rowboat": ["st_boat", 1.0]}
const LAMP_EVERY := 6  # cells along the pier
const DEEP := 1.1  # units that the posts go down
const FLOAT := 0.10  # units that a boat's keel lies under the water

var boards := 0  # cells with a deck
var _boats: Array[Node3D] = []
var _low: Array[float] = []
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


func make(world: WorldMap, pier: Dictionary) -> void:
	name = "Pier"
	var gen := world.generator
	var start: Vector2i = pier.start
	var cells := cells_of(pier)
	boards = cells.size()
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
	for b: Dictionary in pier.berths:
		var kind: Array = BOATS.get(String(b.boat), BOATS.rowboat)
		var r: Rect2i = b.rect
		var mid := Vector2(r.position - start) + (Vector2(r.size) - Vector2.ONE) * 0.5
		var boat := PieceLayer.piece(kind[0], Vector3(mid.x, water() - FLOAT, mid.y), 90.0 if r.size.y > r.size.x else 0.0, kind[1])
		add_child(boat)
		_boats.append(boat)
		_low.append(boat.position.y)


func _process(delta: float) -> void:
	_t += delta
	for i in _boats.size():
		_boats[i].position.y = _low[i] + sin(_t * DockView.BOB_SPEED + i * 2.1) * 0.04
