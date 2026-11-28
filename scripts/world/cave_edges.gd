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
const SWAMP_CREVICE := Color(0.13, 0.145, 0.075, 0.72)

static var _noise: FastNoiseLite

var _world: WorldMap
var _floor: Dictionary
var _cells: Array[Vector2i] = []  # cells the outline may cross: the rim and the floor's edge
var _walls: Array[Node2D] = []
var _seen := {}
var _recheck := 0.0
var _ex := Vector2.ZERO
var _ey := Vector2.ZERO
var _swamp := false


func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
	_world = world
	_floor = lay["floor_cells"]
	_swamp = String(lay.get("style", "")) == "swamp_cave"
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
				if world.is_shown(c):
					_seen[c] = true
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
					if _swamp:
						var v := float(posmod(hash([c.x, c.y, "swamp_wall"]), 100)) / 100.0
						wall.modulate = Color(0.43 + v * 0.04, 0.38 + v * 0.04, 0.32 + v * 0.03, 1.0)
					world.add_child(wall)
					_walls.append(wall)
	if not _seen.is_empty():
		queue_redraw()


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
		# For swamp_cave, also paint grimy dark damp-moss crevice strips right along the inner rim.
		for j in SUB:
			var dv := -0.5 + (j + 0.5) * step
			var run_start := -1
			var moss_start := -1
			for i in SUB + 1:
				var dark := false
				var damp_rim := false
				if i < SUB:
					var du := -0.5 + (i + 0.5) * step
					var fv := _field(Vector2(c) + Vector2(du, dv))
					dark = fv < THRESHOLD
					damp_rim = _swamp and not dark and fv < THRESHOLD + 0.14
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
				if damp_rim and moss_start < 0:
					moss_start = i
				elif not damp_rim and moss_start >= 0:
					var mu0 := -0.5 + moss_start * step - 0.01
					var mu1 := -0.5 + i * step + 0.01
					var mv0 := dv - step * 0.5 - 0.01
					var mv1 := dv + step * 0.5 + 0.01
					draw_colored_polygon(PackedVector2Array([
						center + _ex * mu0 + _ey * mv0, center + _ex * mu1 + _ey * mv0,
						center + _ex * mu1 + _ey * mv1, center + _ex * mu0 + _ey * mv1]), SWAMP_CREVICE)
					moss_start = -1


## Chunk-local grungy wet floor overlay for `style == "swamp_cave"` (`bog_cave`).
## Sits at `z_index = -2` (right above `WorldMap.ground`, below `CaveEdges` at `z_index = -1`),
## positioned at `world.map_to_local(rect.position)` so all draw coordinates stay chunk-local
## with full float precision despite `Dungeons.BASE_X = 100_000`.
## Matches the Tier 1 v2 grungy rotting cave palette: dark wet charcoal-brown mud/stone base,
## murky stagnant olive-black water/sludge pools with sickly olive scum swirls (`#2e3418`) and
## ghostly mist sheen, plus muted rotting olive-ochre moss fringes (`#343819`..`#484a22`).
class BogFloor extends Node2D:
	const SUB_POOL := 6
	const MUD_GLAZE := Color(0.068, 0.062, 0.048, 0.72)
	const MUD_DARK := Color(0.032, 0.034, 0.025, 0.50)
	const STONE_FLECK := Color(0.22, 0.20, 0.16, 0.24)
	const MOSS_PEAT := Color(0.125, 0.132, 0.062, 0.72)
	const MOSS_DARK := Color(0.185, 0.200, 0.088, 0.74)   # #2f3316
	const MOSS_MID := Color(0.220, 0.232, 0.102, 0.68)    # #383b1a
	const MOSS_OCHRE := Color(0.265, 0.272, 0.122, 0.58)  # #44451f
	const POOL_RIM := Color(0.095, 0.102, 0.062, 0.84)    # #181a10
	const SLUDGE_BODY := Color(0.082, 0.102, 0.050, 0.92) # #151a0d
	const WATER_BODY := Color(0.055, 0.072, 0.036, 0.95)  # #0e1209
	const SCUM_SWIRL := Color(0.165, 0.188, 0.084, 0.36)  # #2a3015
	const SCUM_LIGHT := Color(0.215, 0.235, 0.106, 0.28)  # #373c1b
	const MIST_SHEEN := Color(0.56, 0.64, 0.58, 0.11)

	var _world: WorldMap
	var _floor: Dictionary = {}
	var _floor_kind: Dictionary = {}
	var _rect: Rect2i
	var _origin: Vector2i = Vector2i.ZERO
	var _cells: Array[Vector2i] = []
	var _seen := {}
	var _ex := Vector2.ZERO
	var _ey := Vector2.ZERO
	var _noise: FastNoiseLite

	func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
		_world = world
		_floor = lay.get("floor_cells", {})
		_floor_kind = lay.get("floor_kind", {})
		_rect = rect
		_origin = Dungeons.origin(lay["region"], int(lay["level"]))
		name = "BogFloor_%d_%d" % [rect.position.x, rect.position.y]
		position = world.map_to_local(rect.position)
		z_as_relative = false
		z_index = -2
		_ex = world.map_to_local(Vector2i(1, 0)) - world.map_to_local(Vector2i.ZERO)
		_ey = world.map_to_local(Vector2i(0, 1)) - world.map_to_local(Vector2i.ZERO)
		_noise = FastNoiseLite.new()
		_noise.seed = int(lay.get("bog_floor_seed", 1337)) & 0x7fffffff
		_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
		_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
		_noise.fractal_octaves = 2
		_noise.frequency = 0.55

		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				var c := Vector2i(x, y)
				var include := _floor.has(c)
				if not include:
					for dy in range(-1, 2):
						for dx in range(-1, 2):
							if _floor.has(c + Vector2i(dx, dy)):
								include = true
								break
						if include:
							break
				if include:
					_cells.append(c)
					if world.is_shown(c):
						_seen[c] = true
		if not _seen.is_empty():
			queue_redraw()

	func on_cells_revealed(cells: Array[Vector2i]) -> void:
		if _world == null or _world.reveal_all:
			return
		var changed := false
		for c in cells:
			if _rect.has_point(c) and not _seen.has(c) and _cells.has(c):
				_seen[c] = true
				changed = true
		if changed:
			queue_redraw()

	func _pool_weight(cell: Vector2i) -> float:
		var k := String(_floor_kind.get(cell, "mud"))
		if k == "water":
			return 1.0
		if k == "sludge":
			return 0.72
		return 0.0

	func _pool_field(cell: Vector2i, du: float, dv: float) -> float:
		# Smooth bilinear interpolation of nearby pool weights + local noise so pools have organic curved shores.
		var ux := float(cell.x) + du
		var vy := float(cell.y) + dv
		var x0 := floori(ux)
		var y0 := floori(vy)
		var fx := ux - float(x0)
		var fy := vy - float(y0)
		var w00 := _pool_weight(Vector2i(x0, y0))
		var w10 := _pool_weight(Vector2i(x0 + 1, y0))
		var w01 := _pool_weight(Vector2i(x0, y0 + 1))
		var w11 := _pool_weight(Vector2i(x0 + 1, y0 + 1))
		var top := lerpf(w00, w10, fx)
		var bot := lerpf(w01, w11, fx)
		var base := lerpf(top, bot, fy)
		var n := _noise.get_noise_2d((ux - float(_origin.x)) * 1.4, (vy - float(_origin.y)) * 1.4) * 0.22
		return base + n

	func _iso_poly(center: Vector2, u0: float, v0: float, u1: float, v1: float) -> PackedVector2Array:
		return PackedVector2Array([
			center + _ex * u0 + _ey * v0,
			center + _ex * u1 + _ey * v0,
			center + _ex * u1 + _ey * v1,
			center + _ex * u0 + _ey * v1,
		])

	func _iso_blob(center: Vector2, rx: float, ry: float, col: Color, sides: int = 8) -> void:
		var pts := PackedVector2Array()
		pts.resize(sides)
		for i in sides:
			var a := TAU * float(i) / float(sides)
			pts[i] = center + Vector2(cos(a) * rx, sin(a) * ry)
		draw_colored_polygon(pts, col)

	func _draw() -> void:
		var step := 1.0 / float(SUB_POOL)
		for c: Vector2i in _seen:
			var center := _world.map_to_local(c) - position
			var is_floor := _floor.has(c)
			var kind := String(_floor_kind.get(c, "mud"))
			var h := posmod(hash([c.x, c.y, "bog_var"]), 1000)
			var h01 := float(h) / 1000.0

			# 1. Dark wet charcoal-brown mud/stone glaze over the whole cell diamond (plus rim).
			var glaze := Color(MUD_GLAZE.r, MUD_GLAZE.g, MUD_GLAZE.b, MUD_GLAZE.a + (h01 - 0.5) * 0.14)
			draw_colored_polygon(_iso_poly(center, -0.51, -0.51, 0.51, 0.51), glaze)
			if h % 3 != 0:
				var ox := (float(posmod(h * 7, 100)) / 100.0 - 0.5) * 0.42
				var oy := (float(posmod(h * 13, 100)) / 100.0 - 0.5) * 0.42
				_iso_blob(center + _ex * ox + _ey * oy, 11.0 + (h % 7), 5.5 + (h % 4), MUD_DARK, 7)
			if is_floor and kind == "mud" and h % 4 == 0:
				var sx := (float(posmod(h * 19, 100)) / 100.0 - 0.5) * 0.5
				var sy := (float(posmod(h * 29, 100)) / 100.0 - 0.5) * 0.5
				_iso_blob(center + _ex * sx + _ey * sy, 4.5, 2.2, STONE_FLECK, 6)

			if not is_floor:
				# Damp rotting moss creeping onto the cave rim under CaveEdges' cut.
				if h % 2 == 0:
					_iso_blob(center, 15.0, 7.5, MOSS_PEAT, 7)
					_iso_blob(center + Vector2(-3.0, -1.0), 9.0, 4.5, MOSS_DARK, 6)
				continue

			# 2. Rotting olive-ochre moss/bog patches (`#343819`..`#484a22`).
			if kind == "moss":
				_iso_blob(center, 22.0, 11.0, MOSS_PEAT, 8)
				for k in 3:
					var mh := posmod(hash([c.x, c.y, "mt", k]), 1000)
					var mu := (float(mh % 100) / 100.0 - 0.5) * 0.58
					var mv := (float((mh / 10) % 100) / 100.0 - 0.5) * 0.58
					var mc := MOSS_DARK if k == 0 else (MOSS_MID if k == 1 else MOSS_OCHRE)
					_iso_blob(center + _ex * mu + _ey * mv, 9.5 + float(mh % 6), 4.8 + float(mh % 3), mc, 7)
			else:
				# Subtle moss encroachment on wall-adjacent mud/sludge cells.
				var touches_wall := not _floor.has(c + Vector2i(0, -1)) or not _floor.has(c + Vector2i(-1, 0))
				if touches_wall and h % 3 != 2:
					var mu := -0.26 if not _floor.has(c + Vector2i(-1, 0)) else 0.0
					var mv := -0.26 if not _floor.has(c + Vector2i(0, -1)) else 0.0
					_iso_blob(center + _ex * mu + _ey * mv, 12.0, 6.0, MOSS_DARK, 7)

			# 3. Murky stagnant standing water & sludge pools with organic sub-tile shores.
			var any_pool := _pool_weight(c) > 0.0
			if not any_pool:
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						if _pool_weight(c + Vector2i(dx, dy)) > 0.0:
							any_pool = true
							break
					if any_pool:
						break
			if any_pool:
				var has_deep := false
				for j in SUB_POOL:
					var dv := -0.5 + (float(j) + 0.5) * step
					for i in SUB_POOL:
						var du := -0.5 + (float(i) + 0.5) * step
						var pf := _pool_field(c, du, dv)
						if pf < 0.34:
							continue
						var u0 := -0.5 + float(i) * step - 0.02
						var u1 := u0 + step + 0.04
						var v0 := -0.5 + float(j) * step - 0.02
						var v1 := v0 + step + 0.04
						var col := POOL_RIM
						if pf >= 0.62:
							col = WATER_BODY
							has_deep = true
						elif pf >= 0.46:
							col = SLUDGE_BODY
							has_deep = true
						draw_colored_polygon(_iso_poly(center, u0, v0, u1, v1), col)
				# Sparse organic olive scum streaks & thin wet water-sheen ripples (no per-cell dot grid).
				if has_deep and (kind == "water" or kind == "sludge"):
					if h % 10 < 3:
						var sw_u := (float(posmod(h * 11, 100)) / 100.0 - 0.5) * 0.62
						var sw_v := (float(posmod(h * 23, 100)) / 100.0 - 0.5) * 0.62
						var sw_pos := center + _ex * sw_u + _ey * sw_v
						_iso_blob(sw_pos, 13.0 + float(h % 8), 3.6 + float(h % 3) * 0.4, SCUM_SWIRL, 7)
						if h % 4 == 0:
							_iso_blob(sw_pos + Vector2(7.0 - float(h % 9), -1.5), 7.5, 2.0, SCUM_LIGHT, 6)
					if h % 7 < 2:
						var sh_u := (float(posmod(h * 31, 100)) / 100.0 - 0.5) * 0.56
						var sh_v := (float(posmod(h * 17, 100)) / 100.0 - 0.5) * 0.56
						var sh_p := center + _ex * sh_u + _ey * sh_v
						var sh_len := 8.0 + float(h % 9)
						draw_line(sh_p - Vector2(sh_len, 0.5), sh_p + Vector2(sh_len, 0.5), MIST_SHEEN, 1.5)
