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
const OASIS_CREVICE := Color(0.26, 0.15, 0.11, 0.50)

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
var _oasis := false


func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
	_world = world
	_floor = lay["floor_cells"]
	var style := String(lay.get("style", ""))
	_swamp = style == "swamp_cave"
	_oasis = style == "corrupted_oasis"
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
					elif _oasis:
						var v := float(posmod(hash([c.x, c.y, "oasis_wall"]), 100)) / 100.0
						wall.modulate = Color(1.04 + v * 0.08, 0.77 + v * 0.06, 0.45 + v * 0.05, 1.0)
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
					damp_rim = (_swamp or _oasis) and not dark and fv < THRESHOLD + 0.14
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
						center + _ex * mu1 + _ey * mv1, center + _ex * mu0 + _ey * mv1]), OASIS_CREVICE if _oasis else SWAMP_CREVICE)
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


## Chunk-local blood-red corrupted oasis pool & scorched sand overlay for `style == "corrupted_oasis"`.
## Sits at `z_index = -1` (above golden rippled SHORE_SAND ground), and attaches a `z_index = -3`
## `_SandUnderfill` layer behind `WorldMap.ground` so zero dark 1-px diamond seams ever peek through.
## Rasterizes smooth curved organic crimson shorelines into a chunk-local `ImageTexture` (matching
## `CoastField`'s crisp curved contour feel, ZERO stair-steps) with deep crimson center `#6e080e`,
## luminous crimson-ruby mid/rim `#b8141c`, and animated glossy surface shimmer.
class BloodPoolFloor extends Node2D:
	const TEXEL_PX := 2.0  # 2 screen px per texel (32x16 texels/cell) with linear filtering -> silky curves
	const SAND_UNDERFILL := Color(0.72, 0.56, 0.35, 1.0)
	const SCORCH_UNDERFILL := Color(0.14, 0.11, 0.12, 1.0)
	const CHAR_DEEP := Color(0.205, 0.168, 0.172, 1.0)      # volcanic charcoal plate (lifted for underground ambient)
	const CHAR_MID := Color(0.272, 0.226, 0.226, 1.0)       # heat-baked ash-basalt
	const CHAR_ASH := Color(0.345, 0.292, 0.284, 1.0)       # dry ash bevel
	const FISSURE_COL := Color(0.055, 0.043, 0.051, 1.0)    # #0e0b0d volcanic mudcrack fissure
	const DUNE_CREST := Color(1.0, 0.89, 0.62, 1.0)         # warm sunlit indoor sand dune crest highlight
	const DUNE_SHADOW := Color(0.42, 0.22, 0.08, 1.0)       # soft warm terracotta-ochre leeward slip-face shadow
	const POOL_BANK := Color(0.22, 0.03, 0.04, 0.94)
	const BLOOD_RIM := Color(0.722, 0.078, 0.110, 0.97)     # #b8141c luminous crimson-ruby mid/rim
	const BLOOD_DEEP := Color(0.431, 0.031, 0.055, 0.99)    # #6e080e glossy deep crimson center
	const BLOOD_ABYSS := Color(0.28, 0.016, 0.035, 1.0)
	const CRIMSON_RIM := Color(0.84, 0.12, 0.16, 0.55)
	const CRIMSON_SHIMMER := Color(1.0, 0.34, 0.36, 0.44)

	## Solid warm sand (or volcanic charcoal inside the Boss Cavern) painted at z_index = -3
	## (strictly behind WorldMap.ground at -2) to eliminate 1-px black VOID diamond seams.
	class _SandUnderfill extends Node2D:
		var _owner: BloodPoolFloor

		func _ready() -> void:
			z_as_relative = false
			z_index = -3

		func _draw() -> void:
			if _owner == null:
				return
			for c: Vector2i in _owner._underfill_seen:
				var center := _owner._world.map_to_local(c) - _owner.position
				var is_scorch := String(_owner._floor_kind.get(c, "")) == "boss_scorched"
				draw_colored_polygon(_owner._iso_poly(center, -0.53, -0.53, 0.53, 0.53), SCORCH_UNDERFILL if is_scorch else SAND_UNDERFILL)

	var _world: WorldMap
	var _floor: Dictionary = {}
	var _floor_kind: Dictionary = {}
	var _blood_pools: Dictionary = {}
	var _boss_center := Vector2(-999999.0, -999999.0)
	var _boss_rad := 0.0
	var _rect: Rect2i
	var _origin: Vector2i = Vector2i.ZERO
	var _cells: Array[Vector2i] = []
	var _underfill_cells: Array[Vector2i] = []
	var _seen := {}
	var _underfill_seen := {}
	var _underfill: _SandUnderfill
	var _ex := Vector2.ZERO
	var _ey := Vector2.ZERO
	var _noise: FastNoiseLite
	var _pool_tex: ImageTexture
	var _pool_rect := Rect2()
	var _tex_dirty := true
	var _shimmer_t := 0.0
	var _redraw_acc := 0.0
	var _has_pools := false

	func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
		_world = world
		_floor = lay.get("floor_cells", {})
		_floor_kind = lay.get("floor_kind", {})
		_blood_pools = lay.get("blood_pools", {})
		var bcav: Dictionary = lay.get("boss_cavern", {})
		if not bcav.is_empty():
			_boss_center = Vector2(bcav.get("center", Vector2i.ZERO))
			_boss_rad = float(bcav.get("radius", 0.0))
		else:
			_boss_center = Vector2(-999999.0, -999999.0)
			_boss_rad = 0.0
		_rect = rect
		_origin = Dungeons.origin(lay["region"], int(lay["level"]))
		name = "BloodPoolFloor_%d_%d" % [rect.position.x, rect.position.y]
		position = world.map_to_local(rect.position)
		z_as_relative = false
		z_index = -1
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		_ex = world.map_to_local(Vector2i(1, 0)) - world.map_to_local(Vector2i.ZERO)
		_ey = world.map_to_local(Vector2i(0, 1)) - world.map_to_local(Vector2i.ZERO)
		_noise = FastNoiseLite.new()
		_noise.seed = int(lay.get("oasis_floor_seed", 2468)) & 0x7fffffff
		_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
		_noise.fractal_octaves = 2
		_noise.frequency = 0.55

		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				var c := Vector2i(x, y)
				var is_fl := _floor.has(c) or _blood_pools.has(c)
				if is_fl:
					_underfill_cells.append(c)
					if world.is_shown(c):
						_underfill_seen[c] = true
					_cells.append(c)
					if _blood_pools.has(c):
						_has_pools = true
					else:
						for dy in range(-1, 2):
							for dx in range(-1, 2):
								if _blood_pools.has(c + Vector2i(dx, dy)):
									_has_pools = true
									break
							if _has_pools:
								break
					if world.is_shown(c):
						_seen[c] = true
		_underfill = _SandUnderfill.new()
		_underfill.name = "SandUnderfill"
		_underfill.z_as_relative = false
		_underfill.z_index = -3
		_underfill._owner = self
		add_child(_underfill)
		_tex_dirty = true
		if not _underfill_seen.is_empty():
			_underfill.queue_redraw()
		if not _seen.is_empty():
			queue_redraw()

	func on_cells_revealed(cells: Array[Vector2i]) -> void:
		if _world == null or _world.reveal_all:
			return
		var changed := false
		var uf_changed := false
		for c in cells:
			if _rect.has_point(c):
				if not _seen.has(c) and _cells.has(c):
					_seen[c] = true
					changed = true
				if not _underfill_seen.has(c) and _underfill_cells.has(c):
					_underfill_seen[c] = true
					uf_changed = true
		if uf_changed and _underfill != null:
			_underfill.queue_redraw()
		if changed:
			_tex_dirty = true
			queue_redraw()

	func _process(delta: float) -> void:
		if not _has_pools or _seen.is_empty():
			return
		_shimmer_t += delta
		_redraw_acc += delta
		if _redraw_acc >= 0.12:
			_redraw_acc = 0.0
			queue_redraw()

	func _iso_poly(center: Vector2, u0: float, v0: float, u1: float, v1: float) -> PackedVector2Array:
		return PackedVector2Array([
			center + _ex * u0 + _ey * v0,
			center + _ex * u1 + _ey * v0,
			center + _ex * u1 + _ey * v1,
			center + _ex * u0 + _ey * v1,
		])

	func _iso_blob(center: Vector2, rx: float, ry: float, col: Color, sides: int = 10) -> void:
		var pts := PackedVector2Array()
		pts.resize(sides)
		for i in sides:
			var a := TAU * float(i) / float(sides)
			pts[i] = center + Vector2(cos(a) * rx, sin(a) * ry)
		draw_colored_polygon(pts, col)

	## Smooth continuous radial metaball field + organic simplex perturbation for curved pool shores.
	func _smooth_pool_field(u: float, v: float) -> float:
		var f := 0.0
		var bx := floori(u + 0.5)
		var by := floori(v + 0.5)
		for dy in range(-2, 3):
			var iy := by + dy
			var dvy := v - float(iy)
			var dvy2 := dvy * dvy
			for dx in range(-2, 3):
				var ix := bx + dx
				if _blood_pools.has(Vector2i(ix, iy)):
					var dux := u - float(ix)
					f += exp(-(dux * dux + dvy2) / 0.44)
		if f < 0.16:
			return 0.0
		var ox := u - float(_origin.x)
		var oy := v - float(_origin.y)
		var n := _noise.get_noise_2d(ox * 1.15, oy * 1.15) * 0.15 + _noise.get_noise_2d(ox * 2.6 + 41.0, oy * 2.6) * 0.045
		return f + n

	static func _s_hash(ix: int, iy: int) -> float:
		var h := (ix * 374761393 + iy * 668265263) & 0x7fffffff
		h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
		return float(h & 0xffff) / 65535.0

	## Voronoi polygonal plate bisector distance `(edge_dist, cell_hash)` matching `dune_terrain.gdshader`.
	static func _voronoi_cracks(px_u: float, py_v: float) -> Vector2:
		var nx := floori(px_u)
		var ny := floori(py_v)
		var fx := px_u - float(nx)
		var fy := py_v - float(ny)
		var d1 := 8.0
		var d2 := 8.0
		var ch := 0.0
		for j in range(-1, 2):
			var gy := ny + j
			for i in range(-1, 2):
				var gx := nx + i
				var ox := 0.16 + 0.68 * _s_hash(gx, gy)
				var oy := 0.16 + 0.68 * _s_hash(gx + 41, gy + 23)
				var rx := float(i) + ox - fx
				var ry := float(j) + oy - fy
				var d := sqrt(rx * rx + ry * ry)
				if d < d1:
					d2 = d1
					d1 = d
					ch = _s_hash(gx + 9, gy + 5)
				elif d < d2:
					d2 = d
		return Vector2((d2 - d1) * 0.5, ch)

	func _near_seen_boss_floor(u: float, v: float, cell_here: Vector2i) -> bool:
		if _seen.has(cell_here):
			return true
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var nb := cell_here + Vector2i(dx, dy)
				if _seen.has(nb) and absf(u - float(nb.x)) <= 0.88 and absf(v - float(nb.y)) <= 0.88:
					return true
		return false

	## Bakes continuous cracked volcanic scorched earth (across the entire Level 3 Boss Cavern) +
	## subtle wind-swept small indoor sand dunes (in outer caverns) into one cached ImageTexture.
	func _rebuild_pool_texture() -> void:
		_tex_dirty = false
		_pool_tex = null
		_pool_rect = Rect2()
		if _seen.is_empty():
			return

		var has_boss_scorch := _boss_rad > 0.0
		var pad_x := 56.0 if has_boss_scorch else 36.0
		var pad_y := 30.0 if has_boss_scorch else 20.0
		var min_px := Vector2(INF, INF)
		var max_px := Vector2(-INF, -INF)
		for c: Vector2i in _seen:
			var ctr := _world.map_to_local(c) - position
			min_px.x = minf(min_px.x, ctr.x - pad_x)
			min_px.y = minf(min_px.y, ctr.y - pad_y)
			max_px.x = maxf(max_px.x, ctr.x + pad_x)
			max_px.y = maxf(max_px.y, ctr.y + pad_y)

		var w := clampi(ceili((max_px.x - min_px.x) / TEXEL_PX), 4, 1024)
		var h := clampi(ceili((max_px.y - min_px.y) / TEXEL_PX), 4, 1024)
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		var rx0 := float(_rect.position.x)
		var ry0 := float(_rect.position.y)
		var half_w := maxf(1.0, absf(_ex.x))
		var half_h := maxf(1.0, absf(_ex.y))
		var inv_2hw := 0.5 / half_w
		var inv_2hh := 0.5 / half_h

		# Gather local pool centers overlapping this chunk (+ 2-cell border) for fast O(k) metaball eval.
		var expanded_rect := _rect.grow(2)
		var pool_pts: PackedVector2Array = PackedVector2Array()
		if _has_pools:
			for pc: Vector2i in _blood_pools:
				if expanded_rect.has_point(pc):
					pool_pts.append(Vector2(pc))
		var n_pts := pool_pts.size()
		var orig_x := float(_origin.x)
		var orig_y := float(_origin.y)

		# Precompute per-cell interior weight (0.0 next to rock wall -> 1.0 in open chamber floor)
		# so indoor sand drifts soften naturally against cavern walls without clipping wall feet.
		var interior_w := {}
		for c: Vector2i in _seen:
			var open_n := 0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if _floor.has(c + Vector2i(dx, dy)):
						open_n += 1
			interior_w[c] = clampf((float(open_n) - 4.0) / 5.0, 0.0, 1.0)

		for py in h:
			var sy := min_px.y + (float(py) + 0.5) * TEXEL_PX
			var sy_term := sy * inv_2hh
			for px in w:
				var sx := min_px.x + (float(px) + 0.5) * TEXEL_PX
				var sx_term := sx * inv_2hw
				var u := rx0 + sx_term + sy_term
				var v := ry0 + sy_term - sx_term
				var cell_here := Vector2i(floori(u + 0.5), floori(v + 0.5))
				var b_dist := Vector2(u - _boss_center.x, v - _boss_center.y).length() if has_boss_scorch else 9999.0
				var in_boss_zone := has_boss_scorch and b_dist <= _boss_rad + 5.5
				if in_boss_zone:
					if not _near_seen_boss_floor(u, v, cell_here):
						continue
				elif not _seen.has(cell_here):
					continue
				var ox := u - orig_x
				var oy := v - orig_y

				# 1. Smooth crimson blood pool metaball check.
				var f := 0.0
				for k in n_pts:
					var pp := pool_pts[k]
					var dux := u - pp.x
					var dvy := v - pp.y
					var d2 := dux * dux + dvy * dvy
					if d2 < 2.6:
						f += exp(-d2 / 0.44)
				if f >= 0.16:
					var pf := f + _noise.get_noise_2d(ox * 1.15, oy * 1.15) * 0.15 + _noise.get_noise_2d(ox * 2.6 + 41.0, oy * 2.6) * 0.045
					if pf > 0.34:
						var edge_a := smoothstep(0.34, 0.41, pf)
						var col: Color
						if pf < 0.50:
							var t := smoothstep(0.39, 0.50, pf)
							col = POOL_BANK.lerp(BLOOD_RIM, t)
						elif pf < 0.78:
							var t := smoothstep(0.50, 0.78, pf)
							col = BLOOD_RIM.lerp(BLOOD_DEEP, t)
							var rim_band := 1.0 - absf(t * 2.0 - 0.35)
							if rim_band > 0.0:
								col = col.lerp(Color(0.92, 0.16, 0.20, col.a), rim_band * 0.22)
						else:
							var t := smoothstep(0.78, 1.30, pf)
							col = BLOOD_DEEP.lerp(BLOOD_ABYSS, t * 0.65)
						col.a *= edge_a
						img.set_pixel(px, py, col)
						continue

				# 2. Level 3 Boss Cavern: 100% continuous cracked volcanic charcoal scorched earth
				#    (matching the surface Corrupted Oasis scorched crater ground), feathering gradually
				#    into desert sand across the approach tunnel threshold.
				var scorch_raw := 0.0
				if in_boss_zone:
					var sn_m := _noise.get_noise_2d(ox * 0.55 + 4.1, oy * 0.55 + 9.7) * 0.5 + 0.5
					scorch_raw = 1.0 - smoothstep(_boss_rad + 0.6, _boss_rad + 5.0, b_dist + (sn_m - 0.5) * 2.1)
					if scorch_raw > 0.02:
						var sn_f := _noise.get_noise_2d(ox * 1.85 + 17.3, oy * 1.85 + 2.9) * 0.5 + 0.5
						var wx := (sn_m - 0.5) * 0.32
						var wy := (sn_f - 0.5) * 0.32
						var v1 := _voronoi_cracks(u * 0.92 + wx, v * 0.92 + wy)
						var v2 := _voronoi_cracks(u * 2.15 + wx * 1.3, v * 2.15 + wy * 1.3)
						var main_crack := 1.0 - smoothstep(0.018, 0.105, v1.x)
						var fine_crack := (1.0 - smoothstep(0.012, 0.070, v2.x)) * 0.52
						var crack := clampf(main_crack + fine_crack, 0.0, 1.0)
						var lip_bevel := smoothstep(0.075, 0.145, v1.x) * (1.0 - smoothstep(0.145, 0.23, v1.x))
						var plate_tone := clampf(v1.y * 0.46 + sn_m * 0.36 + sn_f * 0.18, 0.0, 1.0)
						var scol := CHAR_DEEP.lerp(CHAR_MID, smoothstep(0.15, 0.65, plate_tone))
						scol = scol.lerp(CHAR_ASH, smoothstep(0.55, 0.92, plate_tone) * 0.72 + lip_bevel * 0.24)
						var center_heat := (1.0 - smoothstep(2.0, _boss_rad * 0.72, b_dist)) * main_crack
						var ftint := Color(
							FISSURE_COL.r + 0.14 * center_heat,
							FISSURE_COL.g + 0.024 * center_heat,
							FISSURE_COL.b + 0.020 * center_heat,
							1.0
						)
						scol = scol.lerp(ftint, crack * 0.86)
						var sa := clampf(smoothstep(0.02, 0.68, scorch_raw), 0.0, 1.0)
						if scorch_raw >= 0.72:
							sa = 1.0
						img.set_pixel(px, py, Color(scol.r, scol.g, scol.b, sa))
						if sa >= 0.96:
							continue

				if not _seen.has(cell_here) or scorch_raw > 0.25:
					continue

				# 3. Subtle wind-swept small indoor sand dunes & gentle drifted mounds over golden SHORE_SAND.
				var iw := float(interior_w.get(cell_here, 0.0))
				if iw <= 0.02:
					continue
				var pool_fade := 1.0 - smoothstep(0.08, 0.32, f)
				var env := iw * pool_fade
				if env <= 0.05:
					continue
				# Low-frequency chamber mound envelope so small sand dunes cluster organically in drifts.
				var mound := smoothstep(-0.18, 0.32, _noise.get_noise_2d(ox * 0.32 + 13.0, oy * 0.32 - 9.0))
				if mound <= 0.04:
					continue
				# Curved wind-swept dune crest wave (perpendicular to NW-SE wind axis, gently warped).
				var warp := _noise.get_noise_2d(ox * 0.48 - 27.0, oy * 0.48 + 19.0) * 1.45
				var phase := (ox * 0.78 + oy * 0.62) * 1.18 + warp
				# Asymmetric dune profile: gentle sunlit windward slope, sharper leeward slip-face shadow.
				var wave := sin(phase) + 0.24 * sin(phase * 2.0 - 0.6)
				var slope := cos(phase) + 0.48 * cos(phase * 2.0 - 0.6)
				# Fine wind-ripple shimmer hugging the upper sunlit crest.
				var crest_hi := smoothstep(0.25, 0.95, wave) * (0.65 + 0.35 * sin((ox * 0.78 + oy * 0.62) * 5.2 + warp * 2.0))
				var strength := env * mound
				if slope >= 0.0:
					var a := clampf((slope * 0.21 + crest_hi * 0.16) * strength, 0.0, 0.39)
					if a > 0.015:
						img.set_pixel(px, py, Color(DUNE_CREST.r, DUNE_CREST.g, DUNE_CREST.b, a))
				else:
					var a := clampf((-slope * 0.29) * strength, 0.0, 0.44)
					if a > 0.015:
						img.set_pixel(px, py, Color(DUNE_SHADOW.r, DUNE_SHADOW.g, DUNE_SHADOW.b, a))

		_pool_tex = ImageTexture.create_from_image(img)
		_pool_rect = Rect2(min_px, Vector2(float(w) * TEXEL_PX, float(h) * TEXEL_PX))

	func _draw() -> void:
		if _seen.is_empty():
			return
		if _tex_dirty:
			_rebuild_pool_texture()
		if _pool_tex != null:
			draw_texture_rect(_pool_tex, _pool_rect, false)
		if not _has_pools:
			return
		# Subtle animated glossy crimson surface shimmer & liquid reflections on pool interior cells.
		for c: Vector2i in _seen:
			if not _blood_pools.has(c):
				continue
			var center := _world.map_to_local(c) - position
			var h := posmod(hash([c.x, c.y, "blood_var"]), 1000)
			var pulse := 0.62 + 0.38 * sin(_shimmer_t * 2.4 + float(h) * 0.03)
			_iso_blob(center, 16.0, 8.0, Color(CRIMSON_RIM.r, CRIMSON_RIM.g, CRIMSON_RIM.b, CRIMSON_RIM.a * 0.26 * pulse), 10)
			var sw_u := (float(posmod(h * 11, 100)) / 100.0 - 0.5) * 0.38
			var sw_v := (float(posmod(h * 23, 100)) / 100.0 - 0.5) * 0.38
			var sp := center + _ex * sw_u + _ey * sw_v + Vector2(sin(_shimmer_t * 1.4 + float(h)) * 2.2, 0.0)
			var slen := 7.0 + float(h % 7)
			var shim := Color(CRIMSON_SHIMMER.r, CRIMSON_SHIMMER.g, CRIMSON_SHIMMER.b, CRIMSON_SHIMMER.a * 0.85 * pulse)
			draw_line(sp - Vector2(slen, 0.3), sp + Vector2(slen, 0.3), shim, 1.8, true)
			if h % 2 == 0:
				_iso_blob(sp + Vector2(0.0, 1.4), slen * 0.68, 2.4, Color(0.92, 0.16, 0.20, 0.22 * pulse), 8)
