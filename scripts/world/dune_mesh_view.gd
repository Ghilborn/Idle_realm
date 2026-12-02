class_name DuneMeshView
extends RefCounted
## Smooth continuous displaced isometric renderer for desert dunes AND sunken oasis lakebeds.
##   - Raised dunes (h > 0): per-chunk diagonal isometric strips (one MeshInstance2D per x + y
##     diagonal) positioned at each diagonal's level-0 screen Y minus sort_bias so WorldMap
##     Y-sorting properly occludes walkers and props behind tall dune crests.
##   - Sunken oasis lakebeds (h < 0): single back-to-front MeshInstance2D per chunk marked with
##     meta `"is_basin" = true`, parented under WorldMap.dune_basins (z_index = -2, BEFORE blends
##     and WaterView) so translucent turquoise water draws cleanly ON TOP of the 3D sloped sand bed!
##
## Thread-safety: `capture_snapshot()` runs strictly on the main thread and captures pure
## PackedFloat32Arrays of flat_weight and oasis basin_depth (+ 1-cell border). `compute_from_snapshot()`
## uses ONLY those grids + scalar/seed config (its own local FastNoiseLite instances, touching ZERO
## WorldGenerator / Mountains / Pois / Roads / DesertOases state), so worker threads never race.
##
## Reuse-first: extracts seamless 3x2 cell-space sand albedo directly from existing terrain.png
## SHORE_SAND tiles (zero duplicate sand PNGs) and binds optional desert_ripple_normal.png.

const RIPPLE_NORMAL_PATH := "res://assets/rendered/desert_ripple_normal.png"
const BASIN_ENCODE_MAX := 1.85  # negative levels mapped into [0.0 .. 0.5] of COLOR.b (covers oasis lakebeds & 2x crater bowls)

static var _material: ShaderMaterial
static var _albedo_tex: Texture2D
static var _material_ready := false


static func material() -> ShaderMaterial:
	if _material_ready and _material != null:
		return _material
	_material_ready = true
	_material = ShaderMaterial.new()
	_material.shader = load("res://shaders/dune_terrain.gdshader")
	_albedo_tex = _extract_sand_albedo()
	_material.set_shader_parameter("sand_albedo", _albedo_tex)
	if ResourceLoader.exists(RIPPLE_NORMAL_PATH):
		var nt := load(RIPPLE_NORMAL_PATH) as Texture2D
		if nt != null:
			_material.set_shader_parameter("ripple_normal", nt)
			_material.set_shader_parameter("has_ripple_normal", 1.0)
	else:
		_material.set_shader_parameter("has_ripple_normal", 0.0)
	var cfg: Dictionary = DesertOases.data().get("dunes", {})
	var sh: Dictionary = cfg.get("shading", {})
	var ang := deg_to_rad(GameData.num(cfg, "ridge_angle_deg", 28.0))
	_material.set_shader_parameter("ridge_cos", cos(ang))
	_material.set_shader_parameter("ridge_sin", sin(ang))
	for key: String in ["sunlit_tint", "shade_tint", "crest_glow", "sky_fill", "wet_rim_tint", "deep_bed_tint"]:
		if sh.has(key):
			var a: Array = sh[key]
			_material.set_shader_parameter(key, Vector3(float(a[0]), float(a[1]), float(a[2])))
	_material.set_shader_parameter("ripple_scale", GameData.num(sh, "ripple_scale", 0.45))
	_material.set_shader_parameter("ripple_strength", GameData.num(sh, "ripple_strength", 0.34))
	return _material


static func reset_material() -> void:
	_material = null
	_albedo_tex = null
	_material_ready = false


## Unwraps the 6 seamless 3x2 torus SHORE_SAND isometric diamonds from existing terrain.png
## into a tileable 192x128 cell-space albedo texture (zero duplicate sand PNG on disk).
static func _extract_sand_albedo() -> Texture2D:
	var cw := 64
	var out_w := cw * 3
	var out_h := cw * 2
	var out := Image.create(out_w, out_h, true, Image.FORMAT_RGBA8)
	var fallback := Color(0.904, 0.750, 0.497, 1.0)
	if TerrainArt._rendered and ResourceLoader.exists(TerrainArt.RENDERED_SHEET):
		var tex := load(TerrainArt.RENDERED_SHEET) as Texture2D
		if tex != null:
			var src_img := tex.get_image()
			if src_img != null:
				if src_img.is_compressed():
					src_img.decompress()
				src_img.convert(Image.FORMAT_RGBA8)
				var cp := TerrainArt.cell_px()
				for iy in out_h:
					var v := (float(iy) + 0.5) / float(cw)
					var ty := int(floorf(v)) % 2
					var fy := 0.06 + (v - floorf(v)) * 0.88
					for ix in out_w:
						var u := (float(ix) + 0.5) / float(cw)
						var tx := int(floorf(u)) % 3
						var fx := 0.06 + (u - floorf(u)) * 0.88
						var at: Vector2i = TerrainArt.SHORE_SAND[tx + 3 * ty]
						var sx := clampi(roundi((0.5 + 0.5 * (fx - fy)) * cp), 2, cp - 3)
						var sy := clampi(roundi((0.5 + 0.25 * (fx + fy)) * cp), cp / 2 + 2, cp - 3)
						var px := src_img.get_pixel(at.x * cp + sx, at.y * cp + sy)
						if px.a < 0.9:
							px = src_img.get_pixel(at.x * cp + cp / 2, at.y * cp + cp * 3 / 4)
						out.set_pixel(ix, iy, Color(px.r, px.g, px.b, 1.0))
				out.generate_mipmaps()
				return ImageTexture.create_from_image(out)
	out.fill(fallback)
	out.generate_mipmaps()
	return ImageTexture.create_from_image(out)


## Quick main-thread check whether a chunk contains any desert cells (including its 1-cell border).
static func chunk_has_dunes(gen: WorldGenerator, chunk: Vector2i, cs: int) -> bool:
	if gen == null or gen.desert_dunes == null or gen._scale < 3:
		return false
	var origin := chunk * cs
	if Dungeons.is_dungeon(origin) or Upstairs.is_upstairs(origin):
		return false
	for y in range(-1, cs + 2, 4):
		for x in range(-1, cs + 2, 4):
			if gen.biome_at(origin + Vector2i(x, y)) == WorldGenerator.Biome.DESERT:
				return true
	if gen.biome_at(origin + Vector2i(cs, cs)) == WorldGenerator.Biome.DESERT:
		return true
	return false


## Main-thread snapshot: pre-samples the (cs + 3) x (cs + 3) flat_weight, sunken basin_depth (oasis
## lakebeds + Corrupted Oasis crater bowls), and continuous scorch_weight grids covering
## [origin - 1 .. origin + cs + 1], and copies only immutable scalar dune params.
## Returns {} if the entire chunk (including border) has no dunes, sunken basins, or scorched ground.
static func capture_snapshot(world: WorldMap, chunk: Vector2i) -> Dictionary:
	var gen := world.generator
	var cs := world.chunk_size
	if not chunk_has_dunes(gen, chunk, cs):
		return {}
	var dunes := gen.desert_dunes
	var oases := gen.desert_oases
	var origin := chunk * cs
	var gw := cs + 3  # integer cells origin.x - 1 .. origin.x + cs + 1 (covers vertices +-0.5 + normal eps)
	var flat := PackedFloat32Array()
	flat.resize(gw * gw)
	var basin := PackedFloat32Array()
	basin.resize(gw * gw)
	var scorch := PackedFloat32Array()
	scorch.resize(gw * gw)
	var collar := PackedFloat32Array()
	collar.resize(gw * gw)
	var any := false
	var any_scorch := false
	var any_collar := false
	for gy in gw:
		var wy := origin.y - 1 + gy
		for gx in gw:
			var wx := origin.x - 1 + gx
			var c := Vector2i(wx, wy)
			var w := dunes.flat_weight(c)
			flat[gy * gw + gx] = w
			var pf := Vector2(wx, wy)
			var oasis_bd := oases.basin_depth_at(pf) if (oases != null and w < 0.05) else 0.0
			var crater_bd := dunes.crater_depth_at(pf) if w < 0.05 else 0.0
			var bd := maxf(oasis_bd, crater_bd)
			basin[gy * gw + gx] = bd
			var sc := dunes.scorch_weight_at(pf)
			scorch[gy * gw + gx] = sc
			var cw := dunes.crater_collar_weight_at(pf)
			collar[gy * gw + gx] = cw
			if sc > 0.002:
				any_scorch = true
			if cw > 0.002:
				any_collar = true
			if w > 0.002 or bd > 0.002 or sc > 0.002 or cw > 0.002:
				any = true
	if not any:
		return {}
	var o := world.map_to_local(Vector2i.ZERO)
	var eu := world.map_to_local(Vector2i(1, 0)) - o
	var ev := world.map_to_local(Vector2i(0, 1)) - o
	var cfg: Dictionary = DesertOases.data().get("dunes", {})
	var mesh_cfg: Dictionary = cfg.get("mesh", {})
	return {
		"chunk": chunk,
		"cs": cs,
		"gw": gw,
		"flat": flat,
		"basin": basin,
		"scorch": scorch if any_scorch else PackedFloat32Array(),
		"has_scorch": any_scorch,
		"collar": collar if any_collar else PackedFloat32Array(),
		"has_collar": any_collar,
		"map_origin": o,
		"eu": eu,
		"ev": ev,
		"params": dunes.export_params(),
		"sub": clampi(int(mesh_cfg.get("subdivisions", 3)), 2, 4),
		"sort_bias": float(mesh_cfg.get("sort_bias_px", 18.0)),
		"low_cutoff": float(mesh_cfg.get("low_cutoff_levels", 0.35)),
		"level_px": Heights.level_px(),
		"alpha_lo": GameData.num(cfg, "smooth_alpha_lo", 0.006),
		"alpha_hi": maxf(0.02, GameData.num(cfg, "smooth_alpha_hi", 0.085)),
	}


static func _encode_height(hh: float, max_lvl: float) -> float:
	if hh >= 0.0:
		return 0.5 + 0.5 * clampf(hh / max_lvl, 0.0, 1.0)
	return 0.5 - 0.5 * clampf(-hh / BASIN_ENCODE_MAX, 0.0, 1.0)


## Pure worker-safe geometry builder: touches ZERO main-thread objects (uses local FastNoiseLite
## instances + pre-sampled flat & basin grid snapshots so adjacent chunks match vertex-for-vertex).
static func compute_from_snapshot(snap: Dictionary) -> Array:
	if snap.is_empty():
		return []
	var chunk: Vector2i = snap["chunk"]
	var cs: int = snap["cs"]
	var gw: int = snap["gw"]
	var flat: PackedFloat32Array = snap["flat"]
	var basin: PackedFloat32Array = snap["basin"]
	var has_scorch: bool = bool(snap.get("has_scorch", false))
	var scorch: PackedFloat32Array = snap.get("scorch", PackedFloat32Array())
	var has_collar: bool = bool(snap.get("has_collar", false))
	var collar: PackedFloat32Array = snap.get("collar", PackedFloat32Array())
	var map_origin: Vector2 = snap["map_origin"]
	var eu: Vector2 = snap["eu"]
	var ev: Vector2 = snap["ev"]
	var params: Dictionary = snap["params"]
	var sub: int = snap["sub"]
	var sort_bias: float = snap["sort_bias"]
	var low_cutoff: float = float(snap.get("low_cutoff", 0.35))
	var level_px: float = snap["level_px"]
	var alpha_lo: float = snap["alpha_lo"]
	var alpha_hi: float = maxf(alpha_lo + 0.015, float(snap["alpha_hi"]))
	var max_lvl := maxf(0.1, float(params["max_levels"]))

	var eval := DesertDunes.LocalEval.new(params)
	var origin := chunk * cs
	var n := cs * sub + 1
	var step := 1.0 / float(sub)

	var heights := PackedFloat32Array()
	heights.resize(n * n)
	var nxs := PackedFloat32Array()
	nxs.resize(n * n)
	var nys := PackedFloat32Array()
	nys.resize(n * n)
	var fws := PackedFloat32Array()
	fws.resize(n * n)
	var bds := PackedFloat32Array()
	bds.resize(n * n)
	var scs := PackedFloat32Array()
	scs.resize(n * n)
	var cws := PackedFloat32Array()
	cws.resize(n * n)
	var peak := 0.0
	var deepest := 0.0
	var max_scorch := 0.0
	var max_collar := 0.0

	const EPS := 0.25
	for j in n:
		var py := float(origin.y) - 0.5 + float(j) * step
		for i in n:
			var px := float(origin.x) - 0.5 + float(i) * step
			var idx := j * n + i
			var fw := _sample_grid(flat, gw, origin, px, py)
			var bd := _sample_grid(basin, gw, origin, px, py)
			var sc := _sample_grid(scorch, gw, origin, px, py) if has_scorch else 0.0
			var cw := _sample_grid(collar, gw, origin, px, py) if has_collar else 0.0
			fws[idx] = fw
			bds[idx] = bd
			scs[idx] = sc
			cws[idx] = cw
			var h := (eval.raw_height(px, py) * fw if fw > 0.0005 else 0.0) - bd
			heights[idx] = h
			if h > peak:
				peak = h
			if bd > deepest:
				deepest = bd
			if sc > max_scorch:
				max_scorch = sc
			if cw > max_collar:
				max_collar = cw
			if h > alpha_lo * 0.25 or fw > 0.01 or bd > 0.002 or sc > 0.002 or cw > 0.002:
				var fxp := _sample_grid(flat, gw, origin, px + EPS, py)
				var fxm := _sample_grid(flat, gw, origin, px - EPS, py)
				var fyp := _sample_grid(flat, gw, origin, px, py + EPS)
				var fym := _sample_grid(flat, gw, origin, px, py - EPS)
				var hxp := (eval.raw_height(px + EPS, py) * fxp if fxp > 0.0005 else 0.0) - _sample_grid(basin, gw, origin, px + EPS, py)
				var hxm := (eval.raw_height(px - EPS, py) * fxm if fxm > 0.0005 else 0.0) - _sample_grid(basin, gw, origin, px - EPS, py)
				var hyp := (eval.raw_height(px, py + EPS) * fyp if fyp > 0.0005 else 0.0) - _sample_grid(basin, gw, origin, px, py + EPS)
				var hym := (eval.raw_height(px, py - EPS) * fym if fym > 0.0005 else 0.0) - _sample_grid(basin, gw, origin, px, py - EPS)
				var hx := (hxp - hxm) / (2.0 * EPS)
				var hy := (hyp - hym) / (2.0 * EPS)
				var nrm := Vector3(-hx * 1.45, -hy * 1.45, 1.0).normalized()
				nxs[idx] = nrm.x
				nys[idx] = nrm.y
			else:
				nxs[idx] = 0.0
				nys[idx] = 0.0

	if peak <= alpha_lo and deepest <= 0.003 and max_scorch <= 0.003 and max_collar <= 0.003:
		return []

	var out: Array = []
	var d_min := origin.x + origin.y
	var d_max := origin.x + origin.y + 2 * cs - 2

	# Sunken oasis & Corrupted Oasis crater bowl mesh accumulated back-to-front (increasing diag) for z = -2.
	var b_verts := PackedVector2Array()
	var b_uvs := PackedVector2Array()
	var b_cols := PackedColorArray()
	var b_idx := PackedInt32Array()

	# Low gentle dune slopes & flat outer scorched rim (max_h < low_cutoff) accumulated back-to-front for z = -1.
	var l_verts := PackedVector2Array()
	var l_uvs := PackedVector2Array()
	var l_cols := PackedColorArray()
	var l_idx := PackedInt32Array()

	for diag in range(d_min, d_max + 1):
		var verts := PackedVector2Array()
		var uvs := PackedVector2Array()
		var cols := PackedColorArray()
		var indices := PackedInt32Array()
		var strip_y := map_origin.y + float(diag) * 16.0 - sort_bias

		var cx0 := maxi(origin.x, diag - origin.y - cs + 1)
		var cx1 := mini(origin.x + cs - 1, diag - origin.y)
		for cx in range(cx0, cx1 + 1):
			var cy := diag - cx
			var li := (cx - origin.x) * sub
			var lj := (cy - origin.y) * sub
			for qj in sub:
				for qi in sub:
					var i00 := (lj + qj) * n + (li + qi)
					var i10 := i00 + 1
					var i11 := i00 + n + 1
					var i01 := i00 + n
					var max_bd := maxf(maxf(bds[i00], bds[i10]), maxf(bds[i11], bds[i01]))
					var max_sc := maxf(maxf(scs[i00], scs[i10]), maxf(scs[i11], scs[i01]))
					var max_cw := maxf(maxf(cws[i00], cws[i10]), maxf(cws[i11], cws[i01]))
					var corner_idx := [i00, i10, i11, i01]
					var corner_off := [
						Vector2i(li + qi, lj + qj),
						Vector2i(li + qi + 1, lj + qj),
						Vector2i(li + qi + 1, lj + qj + 1),
						Vector2i(li + qi, lj + qj + 1),
					]
					if max_bd > 0.003:
						var bbase := b_verts.size()
						for k in 4:
							var ci: int = corner_idx[k]
							var co: Vector2i = corner_off[k]
							var px := float(origin.x) - 0.5 + float(co.x) * step
							var py := float(origin.y) - 0.5 + float(co.y) * step
							var hh := heights[ci]
							var wp := map_origin + eu * px + ev * py
							b_verts.append(Vector2(wp.x, wp.y - hh * level_px))
							b_uvs.append(Vector2(px, py))
							var ba := maxf(maxf(smoothstep(0.003, 0.045, bds[ci]), smoothstep(0.003, 0.05, scs[ci])), cws[ci])
							b_cols.append(Color(nxs[ci] * 0.5 + 0.5, nys[ci] * 0.5 + 0.5, _encode_height(hh, max_lvl), ba))
						b_idx.append_array(PackedInt32Array([bbase, bbase + 1, bbase + 2, bbase, bbase + 2, bbase + 3]))
						continue
					var max_h := maxf(maxf(heights[i00], heights[i10]), maxf(heights[i11], heights[i01]))
					if max_h <= alpha_lo and max_sc <= 0.003 and max_cw <= 0.003 \
							and fws[i00] <= 0.01 and fws[i10] <= 0.01 and fws[i11] <= 0.01 and fws[i01] <= 0.01:
						continue
					if max_h < low_cutoff:
						var lbase := l_verts.size()
						for k in 4:
							var ci: int = corner_idx[k]
							var co: Vector2i = corner_off[k]
							var px := float(origin.x) - 0.5 + float(co.x) * step
							var py := float(origin.y) - 0.5 + float(co.y) * step
							var hh := heights[ci]
							var wp := map_origin + eu * px + ev * py
							l_verts.append(Vector2(wp.x, wp.y - hh * level_px))
							l_uvs.append(Vector2(px, py))
							var la := maxf(maxf(maxf(smoothstep(alpha_lo, alpha_hi, hh), smoothstep(0.01, 0.14, fws[ci])), smoothstep(0.003, 0.05, scs[ci])), cws[ci])
							l_cols.append(Color(nxs[ci] * 0.5 + 0.5, nys[ci] * 0.5 + 0.5, _encode_height(hh, max_lvl), la))
						l_idx.append_array(PackedInt32Array([lbase, lbase + 1, lbase + 2, lbase, lbase + 2, lbase + 3]))
						continue
					var base := verts.size()
					for k in 4:
						var ci: int = corner_idx[k]
						var co: Vector2i = corner_off[k]
						var px := float(origin.x) - 0.5 + float(co.x) * step
						var py := float(origin.y) - 0.5 + float(co.y) * step
						var hh := heights[ci]
						var wp := map_origin + eu * px + ev * py
						verts.append(Vector2(wp.x, wp.y - strip_y - hh * level_px))
						uvs.append(Vector2(px, py))
						# Stay fully opaque across continuous dune basins & scorched transitions; fade smoothly to 0 only at clean flat margins!
						var a := maxf(maxf(maxf(smoothstep(alpha_lo, alpha_hi, hh), smoothstep(0.01, 0.14, fws[ci])), smoothstep(0.003, 0.05, scs[ci])), cws[ci])
						cols.append(Color(nxs[ci] * 0.5 + 0.5, nys[ci] * 0.5 + 0.5, _encode_height(hh, max_lvl), a))
					indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
		if not indices.is_empty():
			out.append({"is_basin": false, "is_low": false, "diag": diag, "strip_y": strip_y, "verts": verts, "uvs": uvs, "cols": cols, "idx": indices})

	if not b_idx.is_empty():
		out.append({"is_basin": true, "is_low": false, "diag": d_min, "strip_y": 0.0, "verts": b_verts, "uvs": b_uvs, "cols": b_cols, "idx": b_idx})
	if not l_idx.is_empty():
		out.append({"is_basin": false, "is_low": true, "diag": d_min, "strip_y": 0.0, "verts": l_verts, "uvs": l_uvs, "cols": l_cols, "idx": l_idx})
	if has_scorch and not out.is_empty():
		var first: Dictionary = out[0]
		first["scorch_grid"] = scorch
		first["scorch_origin"] = Vector2(float(origin.x - 1), float(origin.y - 1))
		first["scorch_size"] = gw
	return out


## Bilinear sample of a pre-captured grid covering [origin.x - 1 .. origin.x + cs + 1].
static func _sample_grid(grid: PackedFloat32Array, gw: int, origin: Vector2i, px: float, py: float) -> float:
	var ix := floori(px)
	var iy := floori(py)
	var fx := px - float(ix)
	var fy := py - float(iy)
	var lx0 := clampi(ix - (origin.x - 1), 0, gw - 1)
	var ly0 := clampi(iy - (origin.y - 1), 0, gw - 1)
	var lx1 := clampi(lx0 + 1, 0, gw - 1)
	var ly1 := clampi(ly0 + 1, 0, gw - 1)
	var w00 := grid[ly0 * gw + lx0]
	var w10 := grid[ly0 * gw + lx1]
	var w01 := grid[ly1 * gw + lx0]
	var w11 := grid[ly1 * gw + lx1]
	return lerpf(lerpf(w00, w10, fx), lerpf(w01, w11, fx), fy)


## Instantiates MeshInstance2D strip nodes from computed data (main thread).
## Basin nodes carry meta `"is_basin" = true` so WorldMap parents them under dune_basins (z = -2, below WaterView).
## Chunks overlapping a Corrupted Oasis bind a compact per-chunk R8 scorch texture on a duplicated ShaderMaterial
## so dune_terrain.gdshader seamlessly renders cracked volcanic charcoal earth + organic feathered desert transition.
static func nodes_from(strips: Array, mat: Material) -> Array[Node2D]:
	var chunk_mat: Material = mat
	if not strips.is_empty() and mat is ShaderMaterial:
		var st0: Dictionary = strips[0]
		if st0.has("scorch_grid"):
			var sg: PackedFloat32Array = st0["scorch_grid"]
			var gw: int = int(st0["scorch_size"])
			if gw > 0 and sg.size() == gw * gw:
				var img := Image.create(gw, gw, false, Image.FORMAT_R8)
				for gy in gw:
					for gx in gw:
						var sv := clampf(sg[gy * gw + gx], 0.0, 1.0)
						img.set_pixel(gx, gy, Color(sv, 0.0, 0.0, 1.0))
				var stex := ImageTexture.create_from_image(img)
				var sm := (mat as ShaderMaterial).duplicate() as ShaderMaterial
				sm.set_shader_parameter("has_scorch", 1.0)
				sm.set_shader_parameter("scorch_tex", stex)
				sm.set_shader_parameter("scorch_origin", st0["scorch_origin"])
				sm.set_shader_parameter("scorch_size", float(gw))
				chunk_mat = sm
	var out: Array[Node2D] = []
	for st: Dictionary in strips:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = st["verts"]
		arrays[Mesh.ARRAY_TEX_UV] = st["uvs"]
		arrays[Mesh.ARRAY_COLOR] = st["cols"]
		arrays[Mesh.ARRAY_INDEX] = st["idx"]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance2D.new()
		node.mesh = mesh
		node.material = chunk_mat
		var is_basin := bool(st.get("is_basin", false))
		var is_low := bool(st.get("is_low", false))
		node.position = Vector2(0.0, float(st["strip_y"]))
		node.name = "OasisBasin" if is_basin else ("DuneLow" if is_low else ("Dune_%d" % int(st["diag"])))
		if is_basin:
			node.set_meta("is_basin", true)
		elif is_low:
			node.set_meta("is_low", true)
		out.append(node)
	return out


## Synchronous build helper (used for immediate focus chunks and headless tests).
static func build(world: WorldMap, chunk: Vector2i) -> Array[Node2D]:
	var snap := capture_snapshot(world, chunk)
	if snap.is_empty():
		return []
	var strips := compute_from_snapshot(snap)
	if strips.is_empty():
		return []
	return nodes_from(strips, material())
