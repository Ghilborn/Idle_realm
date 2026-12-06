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
const GRID_MARGIN := 3  # cells of raw data round it: the field's one, and two more for the wide coast
const COAST_N := 192  # the coast window of the clip include: cells a side (it wraps)
const TEXELS := 4  # field texels a cell (smooth-sampled)

## True while a WorldMap draws water this way (the ground under water is then a bed, not blue tiles).
static var active := false
static var _config: Dictionary = {}

var world: WorldMap
var _chunk := 16
var _material: ShaderMaterial
var _nodes: Dictionary = {}  # chunk -> Polygon2D (or null when the chunk has no water)
var _queue: Array[Vector2i] = []
var _coast_img: Image  # the coast window (see shaders/coast_clip.gdshaderinc), COAST_N x COAST_N cells
var _coast_tex: ImageTexture
var _coast_dirty := false
const BED_REACH := 3.0  # cells in from the shore that are told apart (the raw grid sees every shore this near)
var _bed_img: Image  # cells in from the shore, COAST_N x COAST_N, wrapping: R = (d + 0.5) / 4
var _bed_tex: ImageTexture
var _bed_dirty := false
var _bed_depth := 1.5
var _opaque_at := 3.0
var _carpet_done := false
var _weed_root: Node2D  # seaweed sprites, under the water polygons
var _weed_tex: Texture2D
var _weed_density := 0.1667
var _weed_offset := 0.3
var _weed_scale := 1.0
var _weed_foot := Vector2(64, 98)
var _weed_variants := 6
var _weed_cell := 128
var _weeds: Dictionary = {}  # chunk -> Array of the sprites
var _float_cfg: Dictionary = {}  # data/water.json "floaters": lily pads and duckweed on swamp water (sprites on the water, children of its polygon)
var _float_tex: Texture2D
var _jobs: Dictionary = {}  # chunk -> {task, image}: fields being baked on a worker thread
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
	visible = not OS.get_cmdline_user_args().has("--hidewater")  # dev: see the bed and the coast painting without the water
	z_index = -2
	var cfg := config()
	var dt: Dictionary = cfg.get("depth_texture", {})
	_max_depth = float(dt.get("max_depth_cells", 6.0))
	_pond_per_cell = float(dt.get("pond_depth_per_cell", 0.7))
	_marsh_depth = float(dt.get("marsh_depth_cells", 0.7))
	CoastField.configure(cfg.get("coast", {}), map.chunk_size)
	CoastField.probe = func(c: Vector2i) -> bool:
		var t := map.tile_cached(c)
		return t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH
	_weed_root = Node2D.new()
	_weed_root.name = "Seaweed"
	_weed_root.z_index = 0
	add_child(_weed_root)  # (drawn over the water polygons, see _sink_weed: the bed is painted by the water)
	var sw: Dictionary = cfg.get("seaweed", {})
	_weed_density = float(sw.get("density", 0.1667))
	_weed_offset = float(sw.get("offset", 0.3))
	_weed_scale = float(sw.get("scale", 1.0))
	var ft: Array = sw.get("foot", [64, 98])
	_weed_foot = Vector2(float(ft[0]), float(ft[1]))
	_weed_variants = int(sw.get("variants", 6))
	_weed_cell = int(sw.get("cell", 128))
	var wf := String(sw.get("file", ""))
	if wf != "" and ResourceLoader.exists(wf):
		_weed_tex = load(wf) as Texture2D
	_float_cfg = cfg.get("floaters", {})
	var ff := String(_float_cfg.get("file", ""))
	if ff != "" and ResourceLoader.exists(ff):
		_float_tex = load(ff) as Texture2D
	_coast_img = Image.create(COAST_N, COAST_N, false, Image.FORMAT_RG8)
	_coast_img.fill(Color8(255, 255, 0))  # (all land, far from any coast)
	_coast_tex = ImageTexture.create_from_image(_coast_img)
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
	_bed_img = Image.create(COAST_N, COAST_N, false, Image.FORMAT_RG8)
	_bed_tex = ImageTexture.create_from_image(_bed_img)
	_material.set_shader_parameter("bed_tex", _bed_tex)
	_material.set_shader_parameter("bed_window", float(COAST_N))
	_material.set_shader_parameter("bed_sand", DuneMeshView._extract_sand_albedo())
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
	for k: String in ["shallow", "mid", "deep", "swamp_shallow", "swamp_deep", "oasis_shallow", "oasis_mid", "oasis_deep", "ocean_shallow", "ocean_mid", "ocean_deep", "foam", "sky", "wet_sand"]:
		if cols.has(k):
			var a: Array = cols[k]
			_material.set_shader_parameter(k + "_col", Vector3(float(a[0]), float(a[1]), float(a[2])))
	var ow: Dictionary = DesertOases.data().get("oases", {}).get("water", {})
	for ok: String in ["shallow", "mid", "deep"]:
		if ow.has(ok):
			var oa: Array = ow[ok]
			_material.set_shader_parameter("oasis_" + ok + "_col", Vector3(float(oa[0]), float(oa[1]), float(oa[2])))
	var bed: Dictionary = cfg.get("bed", {})
	_bed_depth = float(bed.get("depth_cells", 1.5))
	_opaque_at = float(bed.get("opaque_at_cells", 3.0))
	_param("bed_depth", bed, "depth_cells")
	_param("swamp_bed_depth", bed, "swamp_depth_cells")
	_param("bed_slope", bed, "slope")
	_param("opaque_at", bed, "opaque_at_cells")
	_param("bed_clear", bed, "clear_at_shore")
	var al: Dictionary = cfg.get("alpha", {})
	_param("alpha_shallow", al, "shallow")
	_param("alpha_deep", al, "deep")
	_param("swamp_alpha_shallow", al, "swamp_shallow")
	_param("swamp_alpha_deep", al, "swamp_deep")
	_param("oasis_alpha_shallow", ow if ow.has("alpha_shallow") else al, "alpha_shallow" if ow.has("alpha_shallow") else "oasis_shallow")
	_param("oasis_alpha_mid", ow if ow.has("alpha_mid") else al, "alpha_mid" if ow.has("alpha_mid") else "oasis_mid")
	_param("oasis_alpha_deep", ow if ow.has("alpha_deep") else al, "alpha_deep" if ow.has("alpha_deep") else "oasis_deep")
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


## True while the water of `chunk` is still to be made.
func is_pending(chunk: Vector2i) -> bool:
	return _queue.has(chunk) or _jobs.has(chunk)


func free_chunk(chunk: Vector2i) -> void:
	_queue.erase(chunk)
	if _jobs.has(chunk):
		ThreadJobs.wait(_jobs[chunk]["task"])
		_jobs.erase(chunk)
	var n: Polygon2D = _nodes.get(chunk)
	if n != null and is_instance_valid(n):
		n.queue_free()
	_nodes.erase(chunk)
	CoastField.forget(chunk)
	for w: Node in _weeds.get(chunk, []):
		if is_instance_valid(w):
			w.queue_free()
	_weeds.erase(chunk)
	var oc := chunk * _chunk
	for y in _chunk:
		for x in _chunk:
			_coast_img.set_pixel(posmod(oc.x + x, COAST_N), posmod(oc.y + y, COAST_N), Color8(255, 0, 0))
	_coast_dirty = true
	CoastField.forget(chunk)
	_write_bed(chunk, PackedFloat32Array())


## Starts the field of one waiting chunk (the nearest to `focus` first) and shows the ones that are done.
## The tiles and depths are read here, a chunk a frame; the baking (about 100 ms) is on a worker thread.
func step(focus: Vector2i) -> void:
	var probe_arg := _arg_value("--probe=")  # dev: at frame 199 print the cells under screen point x,y (which tile draws a line)
	if probe_arg != "" and Engine.get_process_frames() == 199:
		var xy := probe_arg.split(",")
		var gp := get_viewport().get_canvas_transform().affine_inverse() * Vector2(float(xy[0]), float(xy[1]))
		var c0 := world.ground.local_to_map(world.ground.to_local(gp))
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var c := c0 + Vector2i(dx, dy)
				var s := "probe %s tile=%d ground=%s" % [c, world.generator.tile_at(c), world.ground.get_cell_atlas_coords(c)]
				for i in world.blends.size():
					s += " B%d=%d:%s" % [i, world.blends[i].get_cell_source_id(c), world.blends[i].get_cell_atlas_coords(c)]
				s += " carpet=%s" % world.grass.get_cell_atlas_coords(c)
				for i in world.blends.size():
					var sid := world.blends[i].get_cell_source_id(c)
					if sid >= 0:
						var ac := world.blends[i].get_cell_atlas_coords(c)
						var pic := GroundBlend.picture_at(Vector3i(sid, ac.x, ac.y))
						pic.resize(pic.get_width() * 4, pic.get_height() * 4, Image.INTERPOLATE_NEAREST)
						pic.save_png("res://build/mockups/ground_water/pic_%d_%d_B%d.png" % [c.x, c.y, i])
				print(s)
	var hide_arg := "" if OS.get_cmdline_user_args().has("--hidecycle") else _arg_value("--hide=")
	if OS.get_cmdline_user_args().has("--hidecycle") or hide_arg != "":  # dev: hide one layer per 15 frames from frame 60, or layer N all run (--hide=N)
		var k := (Engine.get_process_frames() - 60) / 15 if hide_arg == "" else int(hide_arg)
		var layers: Array = [null, world.ground, world.blends[0], world.blends[1], world.blends[2], world.blends[3], world.grass, world.meadow, world.objects_front, self, _weed_root]
		for i in layers.size():
			if layers[i] != null:
				(layers[i] as CanvasItem).visible = (i != k) or i == 0
	if not _carpet_done and world.grass != null:
		_carpet_done = true
		if world.grass.material == null:
			var cm := ShaderMaterial.new()
			cm.shader = load("res://shaders/carpet_clip.gdshader")
			bind_coast(cm)
			world.grass.material = cm
		elif world.grass.material is ShaderMaterial:  # the sway's carpet material: clips the swamp carpet columns
			var sm := world.grass.material as ShaderMaterial
			bind_coast(sm)
			sm.set_shader_parameter("coast_on", 1.0)
		if world.oasis_grass != null and world.oasis_grass.material is ShaderMaterial:
			var om := world.oasis_grass.material as ShaderMaterial
			bind_coast(om)
			om.set_shader_parameter("coast_on", 1.0)
	if _coast_dirty:
		_coast_dirty = false
		_coast_tex.update(_coast_img)
	if _bed_dirty:
		_bed_dirty = false
		_bed_tex.update(_bed_img)
	for chunk: Vector2i in CoastField.poll():
		_write_coast(chunk, CoastField.field_of(chunk))
		_redraw_coast(chunk)
	for chunk: Vector2i in _jobs.keys():
		var job: Dictionary = _jobs[chunk]
		if ThreadJobs.is_done(job["task"]):
			ThreadJobs.wait(job["task"])
			_jobs.erase(chunk)
			_show(chunk, job["image"], job["weeds"], job["floats"])
	if _queue.is_empty() or _jobs.size() >= 2:
		return
	var best := 0
	for i in range(1, _queue.size()):
		if Vector2(_queue[i] - focus).length_squared() < Vector2(_queue[best] - focus).length_squared():
			best = i
	var chunk: Vector2i = _queue[best]
	_queue.remove_at(best)
	var raw := raw_for_chunk(chunk)
	if raw.has("wait"):
		_queue.append(chunk)  # (its coast field is being made on a worker: again next frame)
		return
	if raw.is_empty():
		_nodes[chunk] = null
		return
	_write_bed(chunk, raw["inland"])
	var job := {"image": null}
	job["task"] = ThreadJobs.start(func() -> void: job["image"] = build_field(raw["wet"], raw["depth"], raw["swamp"], int(raw["n"]), raw["q"], raw["oasis"]))
	job["weeds"] = raw["weeds"]
	job["floats"] = raw["floats"]
	_jobs[chunk] = job


## A chunk's coast field has arrived (cells drawn before had no coast): they draw it now, together with the water.
func _redraw_coast(chunk: Vector2i) -> void:
	if not WorldMap.blending or not world._loaded.has(chunk):
		return
	var rect := Rect2i(chunk * _chunk, Vector2i(_chunk, _chunk)).grow(1)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			if world.ground.get_cell_source_id(cell) != -1:
				world._draw_blend(cell)


## Sets the uniforms of shaders/coast_clip.gdshaderinc on a material (the carpet's, the sway's).
func bind_coast(mat: ShaderMaterial) -> void:
	var o := world.to_global(world.map_to_local(Vector2i.ZERO))
	var eu := world.to_global(world.map_to_local(Vector2i(1, 0))) - o
	var ev := world.to_global(world.map_to_local(Vector2i(0, 1))) - o
	var inv := Transform2D(eu, ev, Vector2.ZERO).affine_inverse()
	mat.set_shader_parameter("coast_tex", _coast_tex)
	mat.set_shader_parameter("coast_origin", o)
	mat.set_shader_parameter("coast_inv_u", inv.x)
	mat.set_shader_parameter("coast_inv_v", inv.y)
	mat.set_shader_parameter("coast_rim_min", CoastField.rim_min)
	mat.set_shader_parameter("coast_rim_max", CoastField.rim_max)


## Writes a chunk's cells into the shore-distance window (R = inland distance, G = ocean shelf depth); an empty `inland` clears them (all land).
func _write_bed(chunk: Vector2i, inland: PackedFloat32Array) -> void:
	var o := chunk * _chunk
	var gen := world.generator if world != null else null
	var finite := gen != null and gen.is_finite_continent()
	for y in _chunk:
		for x in _chunk:
			var d := -0.5 if inland.is_empty() else inland[y * _chunk + x]
			var ocean_t := 0.0
			if finite and not inland.is_empty():
				ocean_t = gen.continent.ocean_shelf_depth(float(o.x + x), float(o.y + y))
				if ocean_t > 0.001 and d > 1.2:
					d = clampf(-gen.continent.coast_sdf(float(o.x + x), float(o.y + y)), 1.2, BED_REACH)
			_bed_img.set_pixel(posmod(o.x + x, COAST_N), posmod(o.y + y, COAST_N), Color((d + 0.5) / 4.0, ocean_t, 0.0))
	# Pad 1-cell border ocean_t on unwritten/cleared neighbors so linear-filtered bed_tex never blends ocean_t toward 0 on chunk edges.
	if finite and not inland.is_empty():
		for by in range(-1, _chunk + 1):
			for bx in range(-1, _chunk + 1):
				if bx >= 0 and bx < _chunk and by >= 0 and by < _chunk:
					continue
				var px := posmod(o.x + bx, COAST_N)
				var py := posmod(o.y + by, COAST_N)
				var cur := _bed_img.get_pixel(px, py)
				if cur.g <= 0.001:
					var ot := gen.continent.ocean_shelf_depth(float(o.x + bx), float(o.y + by))
					if ot > 0.001:
						_bed_img.set_pixel(px, py, Color(cur.r, ot, 0.0))
	_bed_dirty = true


## Cells in from the shore (-0.5 land .. BED_REACH) for the chunk's own cells, row by row: the smooth coast field
## near the line, the chamfer distance further out, lightly blurred. `wet` is the n x n raw grid, `q` the coast field.
static func inland_distances(wet: PackedFloat32Array, n: int, q: PackedInt32Array, chunk: int) -> PackedFloat32Array:
	var dist := shore_distance(wet, n)
	var qn := chunk + 2 * CoastField.BORDER
	var qo := GRID_MARGIN - CoastField.BORDER  # the coast window starts this far into the grid
	var all := PackedFloat32Array()
	all.resize(n * n)
	for y in n:
		for x in n:
			var i := y * n + x
			var d := minf(dist[i], BED_REACH) if wet[i] > 0.5 else -0.5
			var qx := x - qo
			var qy := y - qo
			if qx >= 0 and qy >= 0 and qx < qn and qy < qn:
				var s := -CoastField.dequant(q[qy * qn + qx])  # (> 0 in the water, to 1.5)
				if s < 1.2 or d < 1.2:
					d = clampf(s, -0.5, BED_REACH)
			all[i] = d
	var out := PackedFloat32Array()
	out.resize(chunk * chunk)
	for y in chunk:
		for x in chunk:
			var sum := 0.0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					sum += all[(y + GRID_MARGIN + dy) * n + x + GRID_MARGIN + dx] * (2.0 if dx == 0 else 1.0) * (2.0 if dy == 0 else 1.0)
			out[y * chunk + x] = sum / 16.0
	return out


## Writes a chunk's coast window into the lookup (and clears it for a chunk that goes).
func _write_coast(chunk: Vector2i, f: Dictionary) -> void:
	var n := CoastField.size()
	var o := chunk * _chunk - Vector2i.ONE * CoastField.BORDER
	var q: PackedInt32Array = f["q"]
	var w: PackedInt32Array = f["w"]
	for y in n:
		for x in n:
			var c := Color8(q[y * n + x] * 8, w[y * n + x] * 36, 0)
			_coast_img.set_pixel(posmod(o.x + x, COAST_N), posmod(o.y + y, COAST_N), c)
	_coast_dirty = true


func _show(chunk: Vector2i, img: Image, weeds: Array = [], floats: Array = []) -> void:
	if img == null:
		_nodes[chunk] = null
		return
	var poly := Polygon2D.new()
	poly.material = _material
	poly.texture = ImageTexture.create_from_image(img)
	poly.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var o := chunk * _chunk
	# The chunk's diamond in cell coordinates (cell centres are whole numbers) and the same points in the field's
	# texels: the field starts half a cell before the cell o - MARGIN, TEXELS texels a cell.
	var corners: Array[Vector2] = [
		Vector2(o.x - 0.5, o.y - 0.5), Vector2(o.x + _chunk - 0.5, o.y - 0.5),
		Vector2(o.x + _chunk - 0.5, o.y + _chunk - 0.5), Vector2(o.x - 0.5, o.y + _chunk - 0.5),
	]
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	for c in corners:
		pts.append(_cell_point(c))
		uvs.append((c - Vector2(o) + Vector2(MARGIN + 0.5, MARGIN + 0.5)) * float(TEXELS))
	poly.polygon = pts
	poly.uv = uvs
	add_child(poly)
	move_child(_weed_root, -1)
	_nodes[chunk] = poly
	var sprites: Array = []
	for wd: Array in weeds:
		var sp := Sprite2D.new()
		sp.texture = _weed_tex
		sp.region_enabled = true
		sp.region_rect = Rect2(int(wd[1]) * _weed_cell, 0, _weed_cell, _weed_cell)
		sp.centered = false
		sp.offset = -_weed_foot
		sp.flip_h = bool(wd[4])
		sp.scale = Vector2.ONE * (TerrainArt.layer_scale() * _weed_scale)
		sp.position = _cell_point(Vector2(wd[0]) + Vector2(float(wd[2]), float(wd[3])))
		_sink_weed(sp, wd[0])
		_weed_root.add_child(sp)
		sprites.append(sp)
	var fcell := int(_float_cfg.get("cell", 128))
	var ft: Array = _float_cfg.get("foot", [64, 98])
	for fl: Array in floats:  # lily pads and duckweed: on the water, so children of its polygon (drawn after it)
		var sp := Sprite2D.new()
		sp.texture = _float_tex
		sp.region_enabled = true
		sp.region_rect = Rect2(int(fl[1]) * fcell, 0, fcell, fcell)
		sp.centered = false
		sp.offset = -Vector2(float(ft[0]), float(ft[1]))
		sp.flip_h = bool(fl[4])
		sp.scale = Vector2.ONE * (TerrainArt.layer_scale() * float(_float_cfg.get("scale", 1.0)))
		sp.position = _cell_point(Vector2(fl[0]) + Vector2(float(fl[2]), float(fl[3])))
		poly.add_child(sp)
	if not sprites.is_empty():
		_weeds[chunk] = sprites


## Puts a seaweed sprite down on the sunk bed and fades it into the water (gone where the water is opaque).
func _sink_weed(sp: Sprite2D, cell: Vector2i) -> void:
	if world.generator.biome_at(cell) == WorldGenerator.Biome.SWAMP:
		sp.visible = false  # (murk: nothing of it would show, and it would lie over the lily pads)
		return
	var d := maxf(_bed_img.get_pixel(posmod(cell.x, COAST_N), posmod(cell.y, COAST_N)).r * 4.0 - 0.5, 0.0)
	sp.position.y += minf(d, _bed_depth) * 39.0  # (a cell of height is about 39 px in this view)
	var seen := 1.0 - smoothstep(0.2, _opaque_at, d)
	sp.modulate = Color(0.45, 0.75, 0.85, clampf(seen * 1.3, 0.0, 1.0))


## Map-local pixel of a continuous cell position (whole numbers are cell centres).
func _cell_point(c: Vector2) -> Vector2:
	var o := world.map_to_local(Vector2i.ZERO)
	var eu := world.map_to_local(Vector2i(1, 0)) - o
	var ev := world.map_to_local(Vector2i(0, 1)) - o
	return o + eu * c.x + ev * c.y


## What a chunk's field is made from: {wet, depth, swamp, n} on an n x n grid of cells (the chunk and GRID_MARGIN cells
## round it), or {} when no water is in it.
## Floating swamp sprites (seeded by the world seed and the cell, never baked into a tile): lily pads from `pads.min_shore`
## cells off the shore at about `pads.density`, duckweed clusters hugging the shore (up to `duckweed.max_shore` cells out,
## thinning with distance) and a few in open water. [[cell, variant, offset x, offset y, flip], ...]
func _float_cells(wet: PackedFloat32Array, swamp: PackedFloat32Array, chunk: Vector2i, n: int, gen: WorldGenerator) -> Array:
	var out: Array = []
	if _float_tex == null or _float_cfg.is_empty():
		return out
	var pads: Dictionary = _float_cfg.get("pads", {})
	var dw: Dictionary = _float_cfg.get("duckweed", {})
	var pv: Array = pads.get("variants", [])
	var dv: Array = dw.get("variants", [])
	var off := float(_float_cfg.get("offset", 0.38))
	var o := chunk * _chunk - Vector2i.ONE * GRID_MARGIN
	for y in range(GRID_MARGIN, GRID_MARGIN + _chunk):
		for x in range(GRID_MARGIN, GRID_MARGIN + _chunk):
			var i := y * n + x
			if wet[i] < 0.5 or swamp[i] < 0.5:
				continue
			var dist := 3  # cells to the nearest dry cell (1 = beside the shore), 3 = at least that far
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					if wet[(y + dy) * n + x + dx] < 0.5:
						dist = mini(dist, maxi(absi(dx), absi(dy)))
			var cell := o + Vector2i(x, y)
			if not pv.is_empty() and dist >= int(pads.get("min_shore", 1)) and gen.cell_random(cell, 51) < float(pads.get("density", 0.07)):
				out.append([cell, int(pv[int(gen.cell_random(cell, 52) * pv.size()) % pv.size()]), (gen.cell_random(cell, 53) - 0.5) * 2.0 * off,
					(gen.cell_random(cell, 54) - 0.5) * 2.0 * off, gen.cell_random(cell, 55) < 0.5])
			if dv.is_empty():
				continue
			var p := float(dw.get("density_open", 0.05))
			if dist <= int(dw.get("max_shore", 2)):
				p = float(dw.get("density_shore", 0.55)) / float(dist)
			for k in 2:  # up to two clusters a cell
				if gen.cell_random(cell, 56 + k * 5) < p * (1.0 if k == 0 else 0.5):
					out.append([cell, int(dv[int(gen.cell_random(cell, 57 + k * 5) * dv.size()) % dv.size()]), (gen.cell_random(cell, 58 + k * 5) - 0.5) * 2.0 * off,
						(gen.cell_random(cell, 59 + k * 5) - 0.5) * 2.0 * off, gen.cell_random(cell, 60 + k * 5) < 0.5])
	return out


## Where seaweed grows: water cells at least two cells from any shore (all eight neighbours wet), about `density` of them by
## a hash of the world seed and the cell. [[cell, variant, offset x, offset y, flip], ...]
func _weed_cells(chunk: Vector2i, wet: PackedFloat32Array, n: int, gen: WorldGenerator) -> Array:
	var out: Array = []
	if _weed_tex == null or _weed_density <= 0.0:
		return out
	var o := chunk * _chunk - Vector2i.ONE * GRID_MARGIN
	for y in range(GRID_MARGIN, GRID_MARGIN + _chunk):
		for x in range(GRID_MARGIN, GRID_MARGIN + _chunk):
			var inland := true
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if wet[(y + dy) * n + x + dx] < 0.5:
						inland = false
			if not inland:
				continue
			var cell := o + Vector2i(x, y)
			if gen.biome_at(cell) == WorldGenerator.Biome.DESERT:
				continue  # desert oasis water stays crystal clear (no seaweed)
			if gen.cell_random(cell, 41) >= _weed_density:
				continue
			out.append([cell, int(gen.cell_random(cell, 42) * _weed_variants) % _weed_variants,
				(gen.cell_random(cell, 43) - 0.5) * 2.0 * _weed_offset, (gen.cell_random(cell, 44) - 0.5) * 2.0 * _weed_offset,
				gen.cell_random(cell, 45) < 0.5])
	return out


func raw_for_chunk(chunk: Vector2i) -> Dictionary:
	var gen := world.generator
	var o := chunk * _chunk - Vector2i.ONE * GRID_MARGIN
	var n := _chunk + 2 * GRID_MARGIN
	var wet := PackedFloat32Array()
	var depth := PackedFloat32Array()
	var swamp := PackedFloat32Array()
	var oasis := PackedFloat32Array()
	wet.resize(n * n)
	depth.resize(n * n)
	swamp.resize(n * n)
	oasis.resize(n * n)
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
			var biome := gen.biome_at(cell)
			var is_ocean := gen.is_finite_continent() and gen.is_ocean(cell)
			var is_oasis := (not is_ocean) and tile == WorldGenerator.Tile.WATER and biome == WorldGenerator.Biome.DESERT
			var d := -1.0  # (set below from the distance to the shore unless a big lake, river, or oasis lakebed says)
			if is_ocean:
				var shelf := gen.continent.ocean_shelf_depth(float(cell.x), float(cell.y))
				d = lerpf(0.5, _max_depth, clampf(shelf * 2.2, 0.0, 1.0))
			elif tile == WorldGenerator.Tile.MARSH:
				d = _marsh_depth
			elif is_oasis and gen.desert_oases != null and gen.desert_oases.is_oasis_water(cell):
				# Drive oasis water depth directly from the carved 3D sunken lakebed depression.
				var bd := gen.desert_oases.basin_depth_at(Vector2(cell))
				depth[i] = clampf(bd / 1.05, 0.04, 1.0)
				d = -2.0  # already normalized into depth[i]
			elif gen.water != null:
				var dw: float = gen.water.depth(cell.x, cell.y, 0.0)
				if dw > 0.0:
					d = maxf(dw, 0.6)
			if d != -2.0:
				depth[i] = clampf(d / _max_depth, 0.0, 1.0) if d >= 0.0 else -1.0
			swamp[i] = 1.0 if ((not is_ocean) and (tile == WorldGenerator.Tile.MARSH or biome == WorldGenerator.Biome.SWAMP)) else 0.0
			oasis[i] = 1.0 if is_oasis else 0.0
	if not any:
		return {}
	# Ponds and anything WaterSystem has no depth for: 0 at the shore, rising with the distance in from it.
	var dist := shore_distance(wet, n)
	for i in n * n:
		if depth[i] < 0.0:
			depth[i] = clampf(dist[i] * _pond_per_cell / _max_depth, 0.0, 1.0)
	var cf := CoastField.field_of(chunk)
	if cf.is_empty():
		return {"wait": true}
	return {"wet": wet, "depth": depth, "swamp": swamp, "oasis": oasis, "n": n, "q": cf["q"], "inland": inland_distances(wet, n, cf["q"], _chunk), "weeds": _weed_cells(chunk, wet, n, gen), "floats": _float_cells(wet, swamp, chunk, n, gen)}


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


## Pure part: raw per-cell wetness (0/1), depth (0..1) and swamp (0/1) on an n x n grid (a chunk, a cell of field and two
## more on each side) and the coast field `sq` (CoastField: quantised signed distance, n - 2 cells square, starting one
## cell into the grid) -> RGBA8 field of (n - 4) cells at TEXELS texels a cell. R is the coast field, bilinear between
## the cells exactly as GroundBlend's pictures read it ((s + 1.5) / 3: a half is the coast, above is land), G the blurred
## depth * wet, B the blurred swamp * wet, A the blurred wetness (G and B are divided by it). Null when it has no water.
static func build_field(wet: PackedFloat32Array, depth: PackedFloat32Array, swamp: PackedFloat32Array, n: int, sq: PackedInt32Array, oasis: PackedFloat32Array = PackedFloat32Array()) -> Image:
	var has_oasis := oasis.size() == n * n
	var m := n - 2
	var bw := PackedFloat32Array()
	var bd := PackedFloat32Array()
	var bs := PackedFloat32Array()
	bw.resize(m * m)
	bd.resize(m * m)
	bs.resize(m * m)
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
					var oi := oasis[i] if has_oasis else 0.0
					# Encode meadow=0.5, swamp=1.0, desert oasis=0.0 in B (weighted by wet).
					b += (0.5 + 0.5 * swamp[i] - 0.5 * oi) * wet[i] * w
			if r > 0.0:
				any = true
			bw[y * m + x] = r
			bd[y * m + x] = g
			bs[y * m + x] = b
	if not any:
		return null
	var tex := (n - 4) * TEXELS
	var data := PackedByteArray()
	data.resize(tex * tex * 4)
	for ty in tex:
		var gy := 1.5 + (ty + 0.5) / TEXELS  # grid coordinate, a whole number is a cell's centre
		var by := gy - 1.0  # in the blurred grid and the coast field (both start a cell in)
		var iy := floori(by)
		var fy := by - iy
		for tx in tex:
			var gx := 1.5 + (tx + 0.5) / TEXELS
			var bx := gx - 1.0
			var ix := floori(bx)
			var fx := bx - ix
			var q00 := iy * m + ix
			var q10 := q00 + 1
			var q01 := q00 + m
			var q11 := q01 + 1
			var sv := lerpf(lerpf(CoastField.dequant(sq[q00]), CoastField.dequant(sq[q10]), fx), lerpf(CoastField.dequant(sq[q01]), CoastField.dequant(sq[q11]), fx), fy)
			var o := (ty * tex + tx) * 4
			data[o] = roundi(clampf((sv + CoastField.S_RANGE) / (2.0 * CoastField.S_RANGE), 0.0, 1.0) * 255.0)
			data[o + 1] = roundi(clampf(lerpf(lerpf(bd[q00], bd[q10], fx), lerpf(bd[q01], bd[q11], fx), fy), 0.0, 1.0) * 255.0)
			data[o + 2] = roundi(clampf(lerpf(lerpf(bs[q00], bs[q10], fx), lerpf(bs[q01], bs[q11], fx), fy), 0.0, 1.0) * 255.0)
			data[o + 3] = roundi(clampf(lerpf(lerpf(bw[q00], bw[q10], fx), lerpf(bw[q01], bw[q11], fx), fy), 0.0, 1.0) * 255.0)
	return Image.create_from_data(tex, tex, false, Image.FORMAT_RGBA8, data)


## Dev: the value of a `--name=value` user argument, or "".
static func _arg_value(prefix: String) -> String:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with(prefix):
			return a.substr(prefix.length())
	return ""
