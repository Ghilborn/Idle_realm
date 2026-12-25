extends RefCounted
## How a house of the generator is put together from the kit (stages/stage_2.md, S2-09): kit.json says which model stands for which piece,
## this says where it stands, how its picture runs on from cell to cell, how the roof sags and how the tints drift, so that no cell looks
## like its neighbour. Used by sheet.gd for the pictures of the kit. KitHouse (S2-27) takes these functions over.

const G := 2.40  # the ground storey
const EAVES := 2.41  # the height of the eave line over a one-storey house
const SAG := 0.010  # how far a ridge hangs in its middle, for each unit of its length
const STUB := 0.58  # the top of a low wall in the opened view: the near corner posts end there (the pieces with "clip")
const WAVE := 0.022  # how uneven a slope is

static var _numbers := {}  # mesh -> its surface arrays


static func find(kit: Dictionary, sheet: String, id: String) -> Dictionary:
	return kit.pieces.get(sheet.trim_prefix("kit4/") + "/" + id, kit.pieces.get(id, {}))


static func numbers(mesh: String) -> Array:
	if not _numbers.has(mesh):
		var root := (load("res://assets/world3d/kit/%s.glb" % mesh) as PackedScene).instantiate()
		_numbers[mesh] = ((root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh as Mesh).surface_get_arrays(0)
		root.free()
	return _numbers[mesh]


## One view of a planned building -> [{mesh, at: Transform3D, part, roof: bool, once...}]. `corner`: the cell its own space starts at.
static func spots(kit: Dictionary, view: Array, corner: Vector2, dice: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var seen := {}
	for p: Dictionary in view:
		var k := find(kit, p.sheet, p.id)
		if k.is_empty():
			push_error("no kit model for %s/%s" % [p.sheet, p.id])
			continue
		var turn := 0.0
		if k.turn is String:
			turn = 90.0 if p.has("dir") and int(p.dir[0]) != 0 else 0.0
			if String(k.part) == "in_walls" or String(k.part) == "stub" or String(k.part) == "base":
				pass  # (a far wall's inner face looks into the room: the same way round as a near wall's outer one)
		else:
			turn = float(k.turn)
		var key := "%s %.2f %.2f %.1f" % [p.id, p.u, p.v, 0.0 if k.get("once", false) else p.z]
		if seen.has(key):
			continue
		seen[key] = true
		var mesh: String = k.mesh if k.mesh is String else k.mesh[posmod(hash([dice, p.u, p.v, String(p.id).left(6), roundi(p.z)]), (k.mesh as Array).size())]
		if mesh == "":
			continue
		var at := Vector3(float(p.u) - corner.x + 0.5, float(p.z) / Iso3D.PX_UP + float(k.get("up", 0.0)), float(p.v) - corner.y + 0.5)
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), at)
		if k.has("along"):
			t.origin -= t.basis.x * float(k.along)
		out.append({"mesh": mesh, "at": t, "part": k.part, "roof": String(k.part) == "roof", "id": p.id, "cut": STUB if p.has("clip") else INF,
			"slide": Vector2(float(p.u), -float(p.v)) * float(k.get("shift", 0.0))})
	return out


## What the roof of one building does to a point of it: the ridge hangs in the middle, the slopes are uneven. All pieces ask the same
## function, so they still meet.
class Lie:
	var low := 0.0  # height of the eave line
	var high := 1.0  # height of the ridge
	var from := 0.0  # the main ridge runs from ... to ..., along x or z
	var to := 1.0
	var along_x := true
	var dice := 0.0

	func dip(p: Vector3) -> float:
		var up := clampf((p.y - low) / maxf(high - low, 0.5), 0.0, 1.0)
		var a := clampf(((p.x if along_x else p.z) - from) / maxf(to - from, 1.0), 0.0, 1.0)
		var wave := sin(p.x * 1.9 + dice) * sin(p.z * 2.3 + dice * 1.7) + 0.6 * sin((p.x + p.z) * 0.8 + dice * 0.6)
		return up * (minf(SAG * (to - from), 0.16) * 4.0 * a * (1.0 - a) + WAVE * wave)

	## Light and dark that drift over the house; under the eaves it is darker.
	func shade(p: Vector3, roof: bool) -> float:
		var n := sin(p.x * 0.83 + p.y * 0.31 + dice) * sin(p.z * 0.71 - p.y * 0.47 + dice * 2.1) + 0.5 * sin(p.x * 1.7 - p.z * 1.3 + dice * 0.7)
		return 1.0 + (0.075 if roof else 0.05) * n if roof or p.y > low else (1.0 + 0.05 * n) * lerpf(0.62, 1.0, clampf((low - p.y) / 0.75, 0.0, 1.0))


static func lie(view: Array, corner: Vector2, dice: int) -> Lie:
	var out := Lie.new()
	out.dice = float(posmod(dice, 1000)) * 0.37
	var x := Vector3(INF, -INF, 0)
	var z := Vector3(INF, -INF, 0)
	var foot := INF
	var top := -INF
	for p: Dictionary in view:
		var id := String(p.id)
		if p.role == "roof":
			foot = minf(foot, p.z)
			top = maxf(top, p.z)
		if id.begins_with("rx_cap"):
			x = Vector3(minf(x.x, p.u), maxf(x.y, p.u), x.z + 1)
		elif id.begins_with("ry_cap"):
			z = Vector3(minf(z.x, p.v), maxf(z.y, p.v), z.z + 1)
	out.along_x = x.z >= z.z
	var r := x if out.along_x else z
	var c := corner.x if out.along_x else corner.y
	out.from = r.x - c
	out.to = r.y - c + 1.0
	out.low = foot / Iso3D.PX_UP + EAVES if foot < INF else 100.0
	out.high = top / Iso3D.PX_UP + EAVES if top > -INF else 101.0
	return out


## The floor of an opened house: one tile for each cell of its parts ([x, z, w, d]).
static func floors(kit: Dictionary, parts: Array, corner: Vector2, sort: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var f: Dictionary = kit.floors[sort]
	var many := (f.mesh as Array).size()
	for p: Array in parts:
		for z in range(int(p[1]), int(p[1]) + int(p[3])):
			for x in range(int(p[0]), int(p[0]) + int(p[2])):
				out.append({"mesh": f.mesh[posmod(x * 7 + z * 3 + (x * z) % 3, many)], "id": "floor", "roof": false, "slide": Vector2(x, -z) * float(f.get("shift", 0.0)),
					"at": Transform3D(Basis.IDENTITY, Vector3(x - corner.x + 0.5, 0.0, z - corner.y + 0.5))})
	return out


## All of `list` in one mesh.
static func melt(kit: Dictionary, list: Array[Dictionary], how: Lie) -> ArrayMesh:
	var run := {}
	for k: String in kit.run:
		run[int(k)] = float(kit.run[k])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var pos := PackedVector3Array()
	var nor := PackedVector3Array()
	var tan_ := PackedFloat32Array()
	var col := PackedColorArray()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	for s in list:
		var a := numbers(s.mesh)
		var t: Transform3D = s.at
		var first := pos.size()
		var v: PackedVector3Array = t * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var c: PackedColorArray = (a[Mesh.ARRAY_COLOR] as PackedColorArray).duplicate()
		var uv: PackedVector2Array = (a[Mesh.ARRAY_TEX_UV] as PackedVector2Array).duplicate()
		var along := t.basis.x.dot(t.origin)
		var stack := String(s.id).begins_with("chimney")
		var sink := how.dip(t.origin) if stack else 0.0
		var cut: float = s.get("cut", INF)
		var slide: Vector2 = s.get("slide", Vector2.ZERO)
		var n: PackedInt32Array = (a[Mesh.ARRAY_INDEX] as PackedInt32Array).duplicate()
		if cut < INF:
			var left := PackedInt32Array()
			for i in range(0, n.size(), 3):
				if minf(v[n[i]].y, minf(v[n[i + 1]].y, v[n[i + 2]].y)) < cut:
					left.append_array([n[i], n[i + 1], n[i + 2]])
			n = left
		for i in v.size():
			var p := v[i]
			if p.y > cut:
				p.y = cut
				v[i] = p
			uv[i] += slide
			if p.y > how.low - 0.02:
				p.y -= sink if stack else how.dip(p)
				v[i] = p
			var k := c[i]
			var layer := int(floor(k.a * 64.0))
			var q := how.shade(p, s.roof)
			c[i] = Color(k.r * q, k.g * q, k.b * q, k.a)
			if run.has(layer):
				uv[i].x += run[layer] * along
		pos.append_array(v)
		nor.append_array(Transform3D(t.basis, Vector3.ZERO) * (a[Mesh.ARRAY_NORMAL] as PackedVector3Array))
		var g: PackedFloat32Array = (a[Mesh.ARRAY_TANGENT] as PackedFloat32Array).duplicate()
		for i in range(0, g.size(), 4):
			var w := t.basis * Vector3(g[i], g[i + 1], g[i + 2])
			g[i] = w.x
			g[i + 1] = w.y
			g[i + 2] = w.z
		tan_.append_array(g)
		col.append_array(c)
		uvs.append_array(uv)
		for i in n.size():
			n[i] += first
		idx.append_array(n)
	arrays[Mesh.ARRAY_VERTEX] = pos
	arrays[Mesh.ARRAY_NORMAL] = nor
	arrays[Mesh.ARRAY_TANGENT] = tan_
	arrays[Mesh.ARRAY_COLOR] = col
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	var out := ArrayMesh.new()
	if pos.size() > 0:
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out


## Open shop fronts (GUIDE.md 1, 2026-12-23), which today's generator leaves out: the plain cells beside a shop's street door become counters,
## the one without the sign gets an awning. Works on the pieces of a "full" view; `shut` at night.
static func open_fronts(view: Array, type: String, shop_types: Array, dice: int, shut := false) -> Array:
	if not shop_types.has(type):
		return view
	var door := {}
	for p: Dictionary in view:
		if p.role == "door":
			door = p
	if door.is_empty():
		return view
	var signs := {}
	for p: Dictionary in view:
		if p.role == "sign" or String(p.id).begins_with("lantern"):
			signs["%.1f %.1f" % [p.u, p.v]] = true
	var out: Array = []
	for p: Dictionary in view:
		var beside: bool = p.role == "wall" and p.z < 1.0 and p.get("dir") == door.get("dir") and absf(absf(p.u - door.u) + absf(p.v - door.v) - 1.0) < 0.01
		if not beside:
			out.append(p)
			continue
		var f := String(p.id).right(1)
		var q := p.duplicate()
		q.id = ("shop_closed_" if shut else "shop_open_") + f
		out.append(q)
		if not shut and not signs.has("%.1f %.1f" % [p.u, p.v]):
			var w := p.duplicate()
			w.sheet = "props"
			w.id = "awning1_%s_%s" % [["red", "green", "ochre"][posmod(dice, 3)], f]
			w.role = "addon"
			out.append(w)
	return out
