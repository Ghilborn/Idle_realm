class_name MountainMesh
extends RefCounted
## Draws the mountains (see Mountains) as one continuous surface, chunk by chunk: a
## finely subdivided heightfield in the game's isometric projection, shaded from the
## height itself (sunlit slopes, shadowed faces, rock strata, moss low down and snow on
## the highest peaks), with the edge fading into the ground. Because it is one surface
## and not tiles, a massif reads as a single huge mountain.
##
## Each chunk becomes a set of thin diagonal strips (one per x+y), each its own node at
## its strip's screen height, so the Y-sort draws them correctly with trees and the
## hero: the hero is hidden behind a mountain's far side and in front of its near side.

const SUB := 4  # mesh steps per cell
const PX_PER_CELL_Z := 1.1547 / 45.25  # slope: screen-pixel height change per cell -> rise over run
const LIGHT := Vector3(-0.36, 0.62, 0.70)  # towards the sun, in world axes (x down-right, y down-left, z up)

const ROCK_SHADOW := Color("231f1a")
const ROCK_LIGHT := Color("7e7260")
const ROCK_DARK_STRATA := Color("3a352e")
const MOSS := Color("3a4e26")
const SNOW := Color("f2f4f8")
const ORE_VEINS: Array[Color] = [Color("c98a4b"), Color("a9c3cf"), Color("d8c36a")]


## Builds the strips for one chunk. Returns the nodes to add to the world (empty if the
## chunk holds no mountain). (Mountains are built a chunk at a time: the mask is read here, the
## heavy part, compute(), can run on a worker thread, nodes_from() makes the nodes.)
static func build(world: WorldMap, chunk: Vector2i, material: Material) -> Array[Node2D]:
	var mask := mask_for(world, chunk)
	if mask.is_empty():
		return []
	return nodes_from(compute(world.generator.mountains, chunk, world.chunk_size, mask), material)


## Which cells are solid mountain (the real tile data: clearings, locations and caves carve holes),
## with a one-cell border; empty when the chunk holds no mountain.
static func mask_for(world: WorldMap, chunk: Vector2i) -> PackedByteArray:
	var cs := world.chunk_size
	var origin := chunk * cs
	var w := cs + 2
	var mask := PackedByteArray()
	mask.resize(w * w)
	var any := false
	for j in w:
		for i in w:
			var c := origin + Vector2i(i - 1, j - 1)
			if world.tile_cached(c) == WorldGenerator.Tile.ROCK and not Dungeons.is_dungeon(c):
				mask[j * w + i] = 1
				any = true
	return mask if any else PackedByteArray()


## The strips of a chunk (one per diagonal: {diag, verts, cols, idx}) from its mask; pure data, so it
## may run on a worker thread.
static func compute(m: Mountains, chunk: Vector2i, cs: int, mask: PackedByteArray) -> Array:
	var origin := chunk * cs
	var w := cs + 2
	# Heights on a lattice with a one-step margin (for normals).
	var n := cs * SUB + 1
	var nm := n + 2
	var heights := PackedFloat32Array()
	heights.resize(nm * nm)
	var step := 1.0 / SUB
	var peak := 0.0
	for j in nm:
		var y := origin.y - 0.5 + (j - 1) * step
		for i in nm:
			var x := origin.x - 0.5 + (i - 1) * step
			# Solid-ness at this point: the four nearest cell centres, blended.
			var fx := x - floorf(x)
			var fy := y - floorf(y)
			var ix := int(floorf(x)) - origin.x + 1
			var iy := int(floorf(y)) - origin.y + 1
			var s := (float(mask[iy * w + ix]) * (1.0 - fx) + float(mask[iy * w + ix + 1]) * fx) * (1.0 - fy) \
				+ (float(mask[(iy + 1) * w + ix]) * (1.0 - fx) + float(mask[(iy + 1) * w + ix + 1]) * fx) * fy
			var h := 0.0
			if s > 0.001:
				h = m.height(x, y) * smoothstep(0.0, 1.0, s)
			heights[j * nm + i] = h
			peak = maxf(peak, h)
	if peak < 1.0:
		return []

	# Colours at the inner lattice points, from the shape.
	var th := PackedFloat32Array()  # the same heights stepped into terraces
	th.resize(nm * nm)
	for k in nm * nm:
		th[k] = _terrace(heights[k])
	var colors := PackedColorArray()
	colors.resize(n * n)
	for j in n:
		var y := origin.y - 0.5 + j * step
		for i in n:
			var x := origin.x - 0.5 + i * step
			var k := (j + 1) * nm + i + 1
			var h := heights[k]
			if h < 0.5:
				colors[j * n + i] = Color(0, 0, 0, 0)
				continue
			var sx := (th[k + 1] - th[k - 1]) / (2.0 * step) * PX_PER_CELL_Z
			var sy := (th[k + nm] - th[k - nm]) / (2.0 * step) * PX_PER_CELL_Z
			colors[j * n + i] = _shade(m, x, y, h, Vector3(-sx, -sy, 1.0).normalized(), peak)

	# One strip per diagonal (cell x + y), each its own node.
	var out: Array = []
	var remap := PackedInt32Array()
	remap.resize(n * n)
	for diag in range(origin.x + origin.y, origin.x + origin.y + 2 * cs - 1):
		var verts := PackedVector2Array()
		var cols := PackedColorArray()
		var idx := PackedInt32Array()
		remap.fill(-1)
		var base_y := diag * 16.0
		for cx in range(maxi(origin.x, diag - origin.y - cs + 1), mini(origin.x + cs, diag - origin.y + 1)):
			var cy := diag - cx
			if cy < origin.y or cy >= origin.y + cs:
				continue
			if mask[(cy - origin.y + 1) * w + (cx - origin.x + 1)] == 0 \
					and mask[(cy - origin.y) * w + (cx - origin.x + 1)] == 0 and mask[(cy - origin.y + 1) * w + (cx - origin.x)] == 0 \
					and mask[(cy - origin.y + 2) * w + (cx - origin.x + 1)] == 0 and mask[(cy - origin.y + 1) * w + (cx - origin.x + 2)] == 0:
				continue  # open ground with no mountain beside it
			var li := (cx - origin.x) * SUB
			var lj := (cy - origin.y) * SUB
			for t in range(2 * SUB - 1):  # back to front inside the cell
				for qi in range(maxi(0, t - SUB + 1), mini(SUB, t + 1)):
					var qj := t - qi
					var corners := [Vector2i(li + qi, lj + qj), Vector2i(li + qi + 1, lj + qj), Vector2i(li + qi + 1, lj + qj + 1), Vector2i(li + qi, lj + qj + 1)]
					var flat := true
					for c: Vector2i in corners:
						if heights[(c.y + 1) * nm + c.x + 1] >= 0.5:
							flat = false
					if flat:
						continue
					# Voxel look: every quad is its own flat block, terraced in height, with its
					# own speckle of colour; risers between terraces are shaded darker.
					var base := verts.size()
					var tint := Color(0, 0, 0, 0)
					var lo := 1e9
					var hi := -1e9
					for c: Vector2i in corners:
						tint += colors[c.y * n + c.x] * 0.25
						var hh := th[(c.y + 1) * nm + c.x + 1]
						lo = minf(lo, hh)
						hi = maxf(hi, hh)
					var gx := origin.x * SUB + li + qi
					var gy := origin.y * SUB + lj + qj
					var speck := 0.92 + 0.16 * _hash01(gx, gy)
					tint = Color(tint.r * speck, tint.g * speck, tint.b * speck, tint.a)
					if hi - lo > 0.1:
						tint = Color(tint.r * 0.82, tint.g * 0.82, tint.b * 0.82, tint.a)
					for c: Vector2i in corners:
						var px := origin.x - 0.5 + c.x * step
						var py := origin.y - 0.5 + c.y * step
						verts.append(Vector2((px - py) * 32.0, (px + py) * 16.0 - base_y - th[(c.y + 1) * nm + c.x + 1]))
						cols.append(tint)
					idx.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
		if idx.is_empty():
			continue
		out.append({"diag": diag, "verts": verts, "cols": cols, "idx": idx})
	return out




## The nodes of computed strips.
static func nodes_from(strips: Array, material: Material) -> Array[Node2D]:
	var out: Array[Node2D] = []
	for st: Dictionary in strips:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = st["verts"]
		arrays[Mesh.ARRAY_COLOR] = st["cols"]
		arrays[Mesh.ARRAY_INDEX] = st["idx"]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance2D.new()
		node.mesh = mesh
		node.material = material
		var base_y := float(int(st["diag"])) * 16.0
		node.position = Vector2(0.0, base_y)
		node.name = "Mountain_%d" % int(st["diag"])
		out.append(node)
	return out


const TERRACE := 16.5  # one terrace: 0.42 of a unit, as in the approved voxel mountain mock-up


## Heights snap to terraces (the foot stays smooth so it still fades into the ground).
static func _terrace(h: float) -> float:
	if h < 6.0:
		return h
	var q := h / TERRACE
	var s := clampf((q - floorf(q) - 0.55) / 0.45, 0.0, 1.0)
	return (floorf(q) + s * s * (3.0 - 2.0 * s)) * TERRACE


static func _hash01(a: int, b: int) -> float:
	return float(posmod(a * 73856093 ^ b * 19349663, 1024)) / 1023.0


static func _shade(m: Mountains, x: float, y: float, h: float, normal: Vector3, peak: float) -> Color:
	var diffuse := maxf(0.0, normal.dot(LIGHT.normalized()))
	var lit := 0.16 + 0.9 * diffuse
	# Rock strata: bands that follow the height, wobbled by the grain.
	var g := m.grain(x, y, h)
	var band := 0.5 + 0.5 * sin(h * 0.09 + g * 5.0)
	var base := ROCK_SHADOW.lerp(ROCK_LIGHT, clampf(lit, 0.0, 1.0))
	base = base.lerp(ROCK_DARK_STRATA * (0.8 + 0.5 * lit), band * 0.22 * (1.0 - normal.z * 0.5))
	base = base * (0.92 + 0.16 * g)
	# The foot of the cliffs is darker (shade and soil); gentle low slopes grow moss.
	base = base.lerp(Color(0.16, 0.15, 0.13), clampf(1.0 - h / 70.0, 0.0, 1.0) * 0.15)
	# Moss lies in patches, bare rock showing between them (a gentle slope seen from behind must
	# still read as mountain, not as a green haze).
	var patch := smoothstep(0.0, 0.45, m.grain(x * 0.6 + 31.0, y * 0.6 - 17.0, 0.0))
	if h < 125.0 and normal.z > 0.6:
		base = base.lerp(MOSS * (0.55 + 0.7 * lit), 0.75 * (1.0 - h / 125.0) * patch)
	# The moss skirt: the very foot, as in the approved mock-up.
	var skirt := lerpf(62.0, 34.0, smoothstep(0.75, 0.9, normal.z))  # (shorter on the gentle slopes)
	if h < skirt:
		base = base.lerp(MOSS * (0.5 + 0.6 * lit), 0.85 * (1.0 - h / skirt))
	# Ledges: the step between two terraces is a dark rock face with a lit lip above it.
	if h > 12.0 and normal.z > 0.75:  # (the steep faces are left as approved)
		var q := fposmod(h / TERRACE, 1.0)
		if q > 0.08 and q < 0.62:
			base = base * 0.62
		elif q >= 0.62 and q < 0.92:
			base = base.lerp(ROCK_LIGHT, 0.45)
	# Snow on the high, gentle ground.
	var snow_line := 0.86 * (m.cliff + m.rise)
	if h > snow_line and normal.z > 0.6:
		base = base.lerp(SNOW * (0.75 + 0.3 * lit), clampf((h - snow_line) / 40.0, 0.0, 1.0) * clampf((normal.z - 0.6) * 5.0, 0.0, 1.0))
	base.a = smoothstep(0.5, 7.0, h)  # the foot fades into the ground
	return base
