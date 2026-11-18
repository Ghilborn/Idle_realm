class_name CaveEdges
extends Node2D
## The natural edge of a mine or cave. The cave floor is drawn a tile past the walkable ground
## (into the rim: Dungeons.is_cave_rim), and this cuts it back to a crisp, uneven outline, finer
## than the tiles: a smooth "blob" round the floor (each floor tile adds a soft bump, so straight
## runs stay straight and corners round off) roughened by a little noise, like rock broken by hand.
## Everything outside the outline is painted solid dark, the same as the void beyond. Only cells
## that are on screen (explored) are drawn (the rest is dark anyway).

const SUB := 10  # samples across a tile, each way: how fine the edge is
const SPREAD := 0.42  # how far each floor tile's bump reaches (tile units, squared falloff)
const THRESHOLD := 0.62  # where the outline runs (lower: the floor reaches further)
const ROUGH := 0.22  # how ragged the edge is
const DARK := Color(0, 0, 0)

static var _noise: FastNoiseLite

var _world: WorldMap
var _floor: Dictionary
var _cells: Array[Vector2i] = []  # cells the outline may cross: the rim and the floor's edge
var _walls: Array[Node2D] = []
var _seen := {}
var _recheck := 0.0
var _ex := Vector2.ZERO
var _ey := Vector2.ZERO


func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
	_world = world
	_floor = lay["floor_cells"]
	position = world.map_to_local(rect.position)
	z_index = -1
	if _noise == null:
		_noise = FastNoiseLite.new()
		_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
		_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
		_noise.fractal_octaves = 2
		_noise.frequency = 1.0
	_ex = world.map_to_local(Vector2i(1, 0)) - world.map_to_local(Vector2i.ZERO)
	_ey = world.map_to_local(Vector2i(0, 1)) - world.map_to_local(Vector2i.ZERO)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var near_floor := false
			var near_dark := false
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if _floor.has(c + Vector2i(dx, dy)):
						near_floor = true
					else:
						near_dark = true
			if near_floor and near_dark:
				_cells.append(c)
			if near_floor and not _floor.has(c) and not PropArt.sprite_for("rock_0").is_empty():
				# Walls behind the floor (the far side from the camera) stand tall; those in front
				# of it are low, and only where they actually touch the floor, so the chamber
				# stays open to the camera.
				var back := _floor.has(c + Vector2i(1, 0)) or _floor.has(c + Vector2i(0, 1)) or _floor.has(c + Vector2i(1, 1))
				var front := _floor.has(c + Vector2i(-1, 0)) or _floor.has(c + Vector2i(0, -1))
				if back and front:
					back = false
				if back or front:
					var wall := RockWall.new()
					wall.piece = ("rock_%d" if back else "rock_low_%d") % posmod(hash([c.x, c.y]), 4)
					wall.position = world.map_to_local(c)
					world.add_child(wall)
					_walls.append(wall)


func _exit_tree() -> void:
	for w in _walls:
		if is_instance_valid(w):
			w.queue_free()
	_walls.clear()


func _process(delta: float) -> void:
	_recheck -= delta
	if _recheck > 0.0:
		return
	_recheck = 0.5
	var changed := false
	for c in _cells:
		if not _seen.has(c) and _world.is_shown(c):
			_seen[c] = true
			changed = true
	if changed:
		queue_redraw()


## How much "cave" there is at a point (tile coordinates): a soft bump from every floor tile near
## it, plus a little noise. The outline runs where this crosses THRESHOLD.
func _field(q: Vector2) -> float:
	var f := 0.0
	var base := Vector2i(floori(q.x + 0.5), floori(q.y + 0.5))
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var c := base + Vector2i(dx, dy)
			if _floor.has(c):
				f += exp(-(q - Vector2(c)).length_squared() / SPREAD)
	# A broad wobble (a tile or two across) and a little fine grit along the edge.
	return f + _noise.get_noise_2d(q.x * 0.9, q.y * 0.9) * ROUGH + _noise.get_noise_2d(q.x * 4.0 + 77.0, q.y * 4.0) * ROUGH * 0.25


func _draw() -> void:
	# (Mines lie far out on the grid, millions of pixels from the origin: everything is drawn
	# relative to this node, which sits on its chunk, so the shapes keep their precision.)
	var step := 1.0 / SUB
	for c: Vector2i in _seen:
		var center := _world.map_to_local(c) - position
		# Sample the cell on a SUB x SUB grid; each run of dark samples along a row is one strip.
		for j in SUB:
			var dv := -0.5 + (j + 0.5) * step
			var run_start := -1
			for i in SUB + 1:
				var dark := false
				if i < SUB:
					var du := -0.5 + (i + 0.5) * step
					dark = _field(Vector2(c) + Vector2(du, dv)) < THRESHOLD
				if dark and run_start < 0:
					run_start = i
				elif not dark and run_start >= 0:
					var u0 := -0.5 + run_start * step - 0.01
					var u1 := -0.5 + i * step + 0.01
					var v0 := dv - step * 0.5 - 0.01
					var v1 := dv + step * 0.5 + 0.01
					draw_colored_polygon(PackedVector2Array([
						center + _ex * u0 + _ey * v0, center + _ex * u1 + _ey * v0,
						center + _ex * u1 + _ey * v1, center + _ex * u0 + _ey * v1]), DARK)
					run_start = -1
