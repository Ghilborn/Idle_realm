class_name WaterView
extends Node2D
## Draws water (lakes, rivers, swamp pools) over the ground: translucent, the bed showing through, fading to deep
## blue with depth, with ripples, caustics, shoreline foam and sky glints (shaders/water.gdshader, tuned in
## data/water.json). A child of WorldMap under the ground and its fringes.
##
## Per chunk with water, one Polygon2D covers the chunk's diamond and carries a small field image as its texture
## (see build_field): a texel a cell, a margin of one cell round the chunk so neighbouring chunks join up. The
## shader does the rest from the ground-plane position, so there are no tile changes while playing. Fields are
## made a chunk a frame (step). Water cells' ground tile is a bed (TerrainArt.ground_tile asks `active`).

const CONFIG_PATH := "res://data/water.json"
const MARGIN := 1  # cells of field round the chunk's own

## True while a WorldMap draws water this way (the ground under water is then a bed, not blue tiles).
static var active := false
static var _config: Dictionary = {}

var world: WorldMap
var _chunk := 16
var _material: ShaderMaterial
var _nodes: Dictionary = {}  # chunk -> Polygon2D (or null when the chunk has no water)
var _queue: Array[Vector2i] = []
var _max_depth := 6.0
var _pond_per_cell := 0.7  # pond depth gained per cell in from the shore
var _marsh_depth := 0.7


static func config() -> Dictionary:
	if _config.is_empty():
		_config = GameData.load_json(CONFIG_PATH)
	return _config


## Whether water should be drawn this way at all (data switch, and a real display: headless runs keep the old tiles).
static func wanted() -> bool:
	return bool(config().get("enabled", true)) and DisplayServer.get_name() != "headless"


func setup(map: WorldMap) -> void:
	world = map
	_chunk = map.chunk_size
	name = "Water"
	z_index = -2
	var cfg := config()
	var dt: Dictionary = cfg.get("depth_texture", {})
	_max_depth = float(dt.get("max_depth_cells", 6.0))
	_pond_per_cell = float(dt.get("pond_depth_per_cell", 0.7))
	_marsh_depth = float(dt.get("marsh_depth_cells", 0.7))
	_material = ShaderMaterial.new()
	_material.shader = load("res://shaders/water.gdshader")
	# World-pixel <-> cell plane: p_cells = inv_basis * (pixel - origin).
	var o := map.map_to_local(Vector2i.ZERO)
	var eu := map.map_to_local(Vector2i(1, 0)) - o
	var ev := map.map_to_local(Vector2i(0, 1)) - o
	var inv := Transform2D(eu, ev, Vector2.ZERO).affine_inverse()
	_material.set_shader_parameter("origin", o)
	_material.set_shader_parameter("inv_u", inv.x)  # (cell u, v) = inv_u * dx + inv_v * dy
	_material.set_shader_parameter("inv_v", inv.y)
	_apply_config(cfg)


func _apply_config(cfg: Dictionary) -> void:
	var sh: Dictionary = cfg.get("shore", {})
	_param("shore_threshold", sh, "threshold")
	_param("shore_wobble", sh, "wobble")
	_param("shore_lap", sh, "lap")
	_param("foam_width", sh, "foam_width")
	_param("wet_sand_width", sh, "wet_sand_width")
	_param("wet_sand_alpha", sh, "wet_sand_alpha")
	var cols: Dictionary = cfg.get("colors", {})
	for k: String in ["shallow", "mid", "deep", "swamp_shallow", "swamp_deep", "foam", "sky", "wet_sand"]:
		if cols.has(k):
			var a: Array = cols[k]
			_material.set_shader_parameter(k + "_col", Vector3(float(a[0]), float(a[1]), float(a[2])))
	var al: Dictionary = cfg.get("alpha", {})
	_param("alpha_shallow", al, "shallow")
	_param("alpha_deep", al, "deep")
	_param("swamp_alpha_shallow", al, "swamp_shallow")
	_param("swamp_alpha_deep", al, "swamp_deep")
	_param("alpha_curve", al, "curve")
	_param("alpha_mid", al, "mid")
	var mo: Dictionary = cfg.get("motion", {})
	for k: String in mo:
		if mo[k] is Array and mo[k].size() == 3:
			_material.set_shader_parameter(k, Vector3(float(mo[k][0]), float(mo[k][1]), float(mo[k][2])))
		elif mo[k] is Array:
			_material.set_shader_parameter(k, Vector2(float(mo[k][0]), float(mo[k][1])))
		else:
			_material.set_shader_parameter(k, float(mo[k]))


func _param(param: String, d: Dictionary, key: String) -> void:
	if d.has(key):
		_material.set_shader_parameter(param, float(d[key]))


func queue_chunk(chunk: Vector2i) -> void:
	if not _nodes.has(chunk) and not _queue.has(chunk):
		_queue.append(chunk)


func free_chunk(chunk: Vector2i) -> void:
	_queue.erase(chunk)
	var n: Polygon2D = _nodes.get(chunk)
	if n != null and is_instance_valid(n):
		n.queue_free()
	_nodes.erase(chunk)


## Builds the field of one waiting chunk (the nearest to `focus` first), one a frame.
func step(focus: Vector2i) -> void:
	if _queue.is_empty():
		return
	var best := 0
	for i in range(1, _queue.size()):
		if Vector2(_queue[i] - focus).length_squared() < Vector2(_queue[best] - focus).length_squared():
			best = i
	var chunk: Vector2i = _queue[best]
	_queue.remove_at(best)
	_make(chunk)


func _make(chunk: Vector2i) -> void:
	var img := field_for_chunk(chunk)
	if img == null:
		_nodes[chunk] = null
		return
	var poly := Polygon2D.new()
	poly.material = _material
	poly.texture = ImageTexture.create_from_image(img)
	poly.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var o := chunk * _chunk
	var size := _chunk + 2 * MARGIN
	# The chunk's diamond in cell coordinates (cell centres are whole numbers), and the same points in the field's
	# texels (texel i is the centre of cell o - MARGIN + i, so cell c is at texel c - o + MARGIN + 0.5).
	var corners: Array[Vector2] = [
		Vector2(o.x - 0.5, o.y - 0.5), Vector2(o.x + _chunk - 0.5, o.y - 0.5),
		Vector2(o.x + _chunk - 0.5, o.y + _chunk - 0.5), Vector2(o.x - 0.5, o.y + _chunk - 0.5),
	]
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	for c in corners:
		pts.append(_cell_point(c))
		uvs.append(Vector2(c.x - o.x + MARGIN + 0.5, c.y - o.y + MARGIN + 0.5))
	poly.polygon = pts
	poly.uv = uvs
	add_child(poly)
	_nodes[chunk] = poly
	assert(img.get_width() == size)


## Map-local pixel of a continuous cell position (whole numbers are cell centres).
func _cell_point(c: Vector2) -> Vector2:
	var o := world.map_to_local(Vector2i.ZERO)
	var eu := world.map_to_local(Vector2i(1, 0)) - o
	var ev := world.map_to_local(Vector2i(0, 1)) - o
	return o + eu * c.x + ev * c.y


## The field image of a chunk, or null when no water is in or next to it.
func field_for_chunk(chunk: Vector2i) -> Image:
	var gen := world.generator
	var o := chunk * _chunk - Vector2i.ONE * (MARGIN + 1)
	var n := _chunk + 2 * (MARGIN + 1)
	var wet := PackedFloat32Array()
	var depth := PackedFloat32Array()
	var swamp := PackedFloat32Array()
	wet.resize(n * n)
	depth.resize(n * n)
	swamp.resize(n * n)
	var any := false
	for y in n:
		for x in n:
			var cell := o + Vector2i(x, y)
			var tile := world.tile_cached(cell)
			if tile != WorldGenerator.Tile.WATER and tile != WorldGenerator.Tile.MARSH:
				continue
			any = true
			var i := y * n + x
			wet[i] = 1.0
			var d := -1.0  # (set below from the distance to the shore unless a big lake or river says)
			if tile == WorldGenerator.Tile.MARSH:
				d = _marsh_depth
			elif gen.water != null:
				var dw: float = gen.water.depth(cell.x, cell.y, 0.0)
				if dw > 0.0:
					d = maxf(dw, 0.6)
			depth[i] = clampf(d / _max_depth, 0.0, 1.0) if d >= 0.0 else -1.0
			swamp[i] = 1.0 if (tile == WorldGenerator.Tile.MARSH or gen.biome_at(cell) == WorldGenerator.Biome.SWAMP) else 0.0
	if not any:
		return null
	# Ponds and anything WaterSystem has no depth for: 0 at the shore, rising with the distance in from it.
	var dist := shore_distance(wet, n)
	for i in n * n:
		if depth[i] < 0.0:
			depth[i] = clampf(dist[i] * _pond_per_cell / _max_depth, 0.0, 1.0)
	return build_field(wet, depth, swamp, n)


## Distance (in cells, chamfer) from each cell to the nearest dry one: 0 on land, ~0.5 in a wet cell next to land.
static func shore_distance(wet: PackedFloat32Array, n: int) -> PackedFloat32Array:
	var d := PackedFloat32Array()
	d.resize(n * n)
	var big := 1000.0
	for i in n * n:
		d[i] = big if wet[i] > 0.5 else 0.0
	for pass_i in 2:
		var ys := range(n) if pass_i == 0 else range(n - 1, -1, -1)
		for y in ys:
			var xs := range(n) if pass_i == 0 else range(n - 1, -1, -1)
			for x in xs:
				var best := d[y * n + x]
				for dy in [-1, 0, 1]:
					for dx in [-1, 0, 1]:
						if dx == 0 and dy == 0:
							continue
						if (pass_i == 0 and (dy > 0 or (dy == 0 and dx > 0))) or (pass_i == 1 and (dy < 0 or (dy == 0 and dx < 0))):
							continue
						var xx: int = x + dx
						var yy: int = y + dy
						if xx < 0 or yy < 0 or xx >= n or yy >= n:
							continue
						best = minf(best, d[yy * n + xx] + (1.414 if dx != 0 and dy != 0 else 1.0))
				d[y * n + x] = best
	for i in n * n:
		if d[i] >= big:
			d[i] = 8.0  # (no land in the window at all: as deep as it gets here)
		elif wet[i] > 0.5:
			d[i] -= 0.5  # (the cell centre is half a cell inside the shore line)
	return d


## Pure part: raw per-cell wetness (0/1), depth (0..1) and swamp (0/1) on an n x n grid (the field's own
## size plus one cell of border on each side) -> RGB8 image of n - 2 texels square. R is the wetness softened
## by a 3x3 binomial blur (so a straight shore is 0.5 on the cell edge and corners round off), G the blurred
## depth * wet, B the blurred swamp * wet. Null when it has no water at all.
static func build_field(wet: PackedFloat32Array, depth: PackedFloat32Array, swamp: PackedFloat32Array, n: int) -> Image:
	var m := n - 2
	var data := PackedByteArray()
	data.resize(m * m * 4)
	var any := false
	for y in m:
		for x in m:
			var r := 0.0
			var g := 0.0
			var b := 0.0
			for dy in 3:
				var wy := 2.0 if dy == 1 else 1.0
				for dx in 3:
					var w := wy * (2.0 if dx == 1 else 1.0) / 16.0
					var i := (y + dy) * n + x + dx
					r += wet[i] * w
					g += depth[i] * wet[i] * w
					b += swamp[i] * wet[i] * w
			if r > 0.0:
				any = true
			var o := (y * m + x) * 4
			data[o] = 255 if wet[(y + 1) * n + x + 1] > 0.5 else 0  # the cell itself, raw: the shader blends it as GroundBlend does
			data[o + 1] = roundi(clampf(g, 0.0, 1.0) * 255.0)
			data[o + 2] = roundi(clampf(b, 0.0, 1.0) * 255.0)
			data[o + 3] = roundi(clampf(r, 0.0, 1.0) * 255.0)
	if not any:
		return null
	return Image.create_from_data(m, m, false, Image.FORMAT_RGBA8, data)
