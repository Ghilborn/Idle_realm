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

const ROCK_SHADOW := Color("2b2926")
const ROCK_LIGHT := Color("a49d8f")
const ROCK_DARK_STRATA := Color("45413b")
const MOSS := Color("56693a")
const SNOW := Color("eef2f4")
const ORE_VEINS: Array[Color] = [Color("c98a4b"), Color("a9c3cf"), Color("d8c36a")]


## Builds the strips for one chunk. Returns the nodes to add to the world (empty if the
## chunk holds no mountain).
static func build(world: WorldMap, chunk: Vector2i, material: Material) -> Array[Node2D]:
	var gen := world.generator
	var m := gen.mountains
	var cs := world.chunk_size
	var origin := chunk * cs
	# Which cells are solid mountain (the real tile data: clearings, locations and
	# caves carve holes), with a one-cell border.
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
	if not any:
		return []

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
			var sx := (heights[k + 1] - heights[k - 1]) / (2.0 * step) * PX_PER_CELL_Z
			var sy := (heights[k + nm] - heights[k - nm]) / (2.0 * step) * PX_PER_CELL_Z
			colors[j * n + i] = _shade(m, x, y, h, Vector3(-sx, -sy, 1.0).normalized(), peak)

	# One strip per diagonal (cell x + y), each its own node.
	var out: Array[Node2D] = []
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
					var ids: Array[int] = []
					for c: Vector2i in corners:
						var lat := c.y * n + c.x
						var id := remap[lat]
						if id < 0:
							id = verts.size()
							remap[lat] = id
							var px := origin.x - 0.5 + c.x * step
							var py := origin.y - 0.5 + c.y * step
							verts.append(Vector2((px - py) * 32.0, (px + py) * 16.0 - base_y - heights[(c.y + 1) * nm + c.x + 1]))
							cols.append(colors[lat])
						ids.append(id)
					idx.append_array(PackedInt32Array([ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]]))
		if idx.is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_COLOR] = cols
		arrays[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance2D.new()
		node.mesh = mesh
		node.material = material
		node.position = Vector2(0.0, base_y)
		node.name = "Mountain_%d" % diag
		out.append(node)
	return out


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
	base = base.lerp(Color(0.16, 0.15, 0.13), clampf(1.0 - h / 70.0, 0.0, 1.0) * 0.45)
	if h < 190.0 and normal.z > 0.82:
		base = base.lerp(MOSS * (0.6 + 0.6 * lit), 0.34 * (1.0 - h / 190.0) * (0.6 + 0.4 * g))
	# Snow on the high, gentle ground.
	var snow_line := 0.86 * (m.cliff + m.rise)
	if h > snow_line and normal.z > 0.7:
		base = base.lerp(SNOW * (0.75 + 0.3 * lit), clampf((h - snow_line) / 90.0, 0.0, 0.85) * clampf((normal.z - 0.7) * 5.0, 0.0, 1.0))
	base.a = smoothstep(0.5, 7.0, h)  # the foot fades into the ground
	return base
