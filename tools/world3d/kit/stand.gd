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
	if sheet == RoofLife.SHEET:
		return KitHouse.find(sheet, id)
	return kit.pieces.get(sheet.trim_prefix("kit4/") + "/" + id, kit.pieces.get(id, {}))


static func numbers(mesh: String) -> Array:
	if not _numbers.has(mesh):
		var root := (load(KitHouse.file_of(mesh)) as PackedScene).instantiate()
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
		turn += float(p.get("turn", 0.0))
		var key := "%s %.2f %.2f %.1f" % [p.id, p.u, p.v, 0.0 if k.get("once", false) else p.z]
		if seen.has(key):
			continue
		seen[key] = true
		var mesh: String = k.mesh if k.mesh is String else k.mesh[0 if p.get("calm", false) else posmod(hash([dice, p.u, p.v, String(p.id).left(6), roundi(p.z)]), (k.mesh as Array).size())]
		if k.get("walk", false):  # its models follow each other along the wall
			mesh = k.mesh[(KitHouse.walked(turn, float(p.u) - corner.x, float(p.v) - corner.y) + (KitHouse.risen(float(p.z)) if k.get("rise", false) else 0)) % (k.mesh as Array).size()]
		if mesh == "":
			continue
		var at := Vector3(float(p.u) - corner.x + 0.5, float(p.z) / Iso3D.PX_UP + float(k.get("up", 0.0)), float(p.v) - corner.y + 0.5)
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), at)
		if k.has("along"):
			t.origin -= t.basis.x * float(k.along)
		if p.has("size"):
			t.basis = t.basis.scaled(Vector3.ONE * float(p.size))
		out.append({"mesh": mesh, "at": t, "part": k.part, "roof": String(k.part) == "roof", "id": p.id, "cut": STUB if p.has("clip") else INF,
			"slide": Vector2(float(p.u), -float(p.v)) * float(p.get("shift", k.get("shift", 0.0))), "life": p.role == "life", "tone": p.get("tone", 1.0)})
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
	var soft := 1.0  # a log house has settled more than others

	func dip(p: Vector3) -> float:
		var up := clampf((p.y - low) / maxf(high - low, 0.5), 0.0, 1.0)
		var a := clampf(((p.x if along_x else p.z) - from) / maxf(to - from, 1.0), 0.0, 1.0)
		var wave := sin(p.x * 1.9 + dice) * sin(p.z * 2.3 + dice * 1.7) + 0.6 * sin((p.x + p.z) * 0.8 + dice * 0.6)
		return up * soft * (minf(SAG * (to - from), 0.16) * 4.0 * a * (1.0 - a) + WAVE * wave)

	## Light and dark that drift over the house; under the eaves and at the foot of a wall it is darker.
	func shade(p: Vector3, roof: bool) -> float:
		var n := sin(p.x * 0.83 + p.y * 0.31 + dice) * sin(p.z * 0.71 - p.y * 0.47 + dice * 2.1) + 0.5 * sin(p.x * 1.7 - p.z * 1.3 + dice * 0.7)
		if roof or p.y > low:
			return 1.0 + (0.075 if roof else 0.05) * n
		return (1.0 + 0.05 * n) * lerpf(0.62, 1.0, clampf((low - p.y) / 0.75, 0.0, 1.0)) * lerpf(0.70, 1.0, smoothstep(0.0, 1.0, p.y))


static func lie(view: Array, corner: Vector2, dice: int) -> Lie:
	var out := Lie.new()
	out.dice = float(posmod(dice, 1000)) * 0.37
	var x := Vector3(INF, -INF, 0)
	var z := Vector3(INF, -INF, 0)
	var foot := INF
	var top := -INF
	for p: Dictionary in view:
		var id := String(p.id)
		if String(p.sheet).ends_with("walls4_log"):
			out.soft = 2.2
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
	if r.z > 0.0:  # (a flat roof has no ridge)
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
static func melt(kit: Dictionary, list: Array[Dictionary], how: Lie, room := false) -> ArrayMesh:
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
		if KitHouse.own_array(s.mesh) != "":
			along += floorf(t.basis.z.dot(t.origin) + 0.1) * KitHouse.HOP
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
	if pos.is_empty():
		return ArrayMesh.new()
	var own := ""
	for s in list:
		own = own if own != "" else KitHouse.own_array(s.mesh)
	var both := KitHouse.dressed(arrays, own)
	for i in both[1].size():
		(both[0] as ArrayMesh).surface_set_material(i, KitHouse._material(both[1][i], room))
	return both[0]


static func _place(p: Dictionary) -> Vector2:
	return Vector2(p.u, p.v)


## What the generator's plan leaves out or does not think of, put right in the pieces of a "full" view before spots():
## open shop fronts (GUIDE.md 1, 2026-12-23; `shut` at night), a door behind a balcony and no window under it, no dormer at a chimney's foot, no gable inside a roof.
static func dress(view: Array, type: String, shop_types: Array, dice: int, shut := false) -> Array:
	var door := {}
	var signs := {}
	var balconies: Array = []
	var stacks: Array = []
	var slopes := {}  # way it falls and cell -> how high its slope starts
	var verges := {}  # the peaks of gables that show their verge
	var hung: Array = []  # what hangs on the walls or stands at them: [place, how many cells of the wall it takes]
	for p: Dictionary in view:
		var id := String(p.id)
		if p.role == "door":
			door = p
		elif p.role == "sign" or id.begins_with("lantern"):
			signs[_place(p).snapped(Vector2(0.5, 0.5))] = true
		elif id.begins_with("balcony"):
			balconies.append(p)
		elif p.role == "chimney":
			stacks.append(_place(p))
		if id.contains("_pk") and id.ends_with("_rim"):
			verges[_place(p) - (Vector2(0.5, 0.0) if id.begins_with("gx") else Vector2(0.0, 0.5))] = true
		if p.role == "roof" and id.begins_with("r") and not id.contains("cap"):
			slopes["%s %s" % [id.left(2), _place(p)]] = p.z
		if p.role in ["door", "sign", "dressing"] or (p.role == "addon" and p.z < 1.0):
			hung.append([_place(p), int(id) if id.begins_with("porch_long") or id.begins_with("lean_to") else 1])
	var stall := {}  # one cell beside the door, the one without the sign
	if shop_types.has(type) and not door.is_empty():
		for p: Dictionary in view:
			if p.role == "wall" and p.z < 1.0 and p.get("dir") == door.get("dir") and absf(_place(p).distance_to(_place(door)) - 1.0) < 0.01:
				var better := not signs.has(_place(p).snapped(Vector2(0.5, 0.5))) and (stall.is_empty() or posmod(dice, 2) == 0)
				if better:
					stall = p
	var logs := view.any(func(o: Dictionary) -> bool: return String(o.sheet).ends_with("walls4_log"))
	var out: Array = KitHouse.lived_in(view, door, hung, dice) if logs and stall.is_empty() else []
	var hatches := 0
	for p: Dictionary in view:
		var id := String(p.id)
		var f := id.right(1)
		if KitHouse.beside_porch(p, out):
			p = p.duplicate()
			p["calm"] = true
		if id == "flat_deck_py_nx":  # (one hatch is enough for a house with a notch)
			hatches += 1
			if hatches > 1 and not KitHouse.find(p.sheet, id + "_plain").is_empty():
				p = p.duplicate()
				p.id = id + "_plain"
		if p.role == "chimney" and logs:
			p = p.duplicate()
			p.id = id.replace("chimney", "chimney_rough")
		if id in ["post_outer", "post_outer_upper"] or p.role == "chimney" and not logs:
			p = KitHouse.of_style(p, view)
		if id.begins_with("dormer") and stacks.any(func(s: Vector2) -> bool: return s.distance_to(_place(p)) < 1.6):
			p = _clear_of(p, view, stacks)
			if p.is_empty():
				continue
		if id == "val_mid":
			var other := _ridge_in_slope(p, view, slopes)
			if other.is_empty():
				other = KitHouse._crease_at_gable(p, view)
			if not other.is_empty():
				out.append_array(other)
				continue
		p = KitHouse.eave_beside(p, view)
		if id.contains("_pk") and slopes.get("%s %s" % (["ry", _place(p) - Vector2(0.5, 0.0)] if id.begins_with("gx") else ["rx", _place(p) - Vector2(0.0, 0.5)]), -INF) > p.z - 1.0:
			continue  # (a gable inside a slope that goes on: its verge would stick out of the slates)
		if id.ends_with("_peak") and verges.has(_place(p) - (Vector2(0.0, 0.25) if id.begins_with("rx") else Vector2(0.25, 0.0))):
			p = p.duplicate()
			p.id += "_end"  # (the plan leaves the end out where another roof starts lower down)
		if not stall.is_empty() and is_same(p, stall):
			var q := p.duplicate()
			q.id = ("shop_closed_" if shut else "shop_open_") + f
			out.append(q)
			var porch := view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with("porch_") and o.id != "porch_steps_" + f and o.get("dir") == p.get("dir") and _place(o).distance_to(_place(p)) < maxf(int(o.id), 1.0) + 0.1)
			if not shut and not porch:  # (a porch is roof enough)
				var w := p.duplicate()
				w.sheet = "props"
				w.id = "awning1_%s_%s" % [["red", "green", "ochre"][posmod(dice, 3)], f]
				w.role = "addon"
				out.append(w)
			continue
		if p.role == "wall":
			for b: Dictionary in balconies:
				if b.dir != p.dir:
					continue
				var off := _place(b).distance_to(_place(p))
				var storey: float = p.z / Iso3D.PX_UP
				if off < 0.1 and storey > 1.0 and storey < 3.0:
					p = p.duplicate()
					p.id = "upper_door_" + f
				elif off < 1.1 and storey < 3.0 and id.contains("window"):
					p = p.duplicate()
					p.id = ("wall_plain_" if storey < 1.0 else "upper_plain_") + f
			if id.begins_with("wall_plain") and hung.any(func(h: Array) -> bool: return h[0].distance_to(_place(p)) < h[1] + 0.1):
				p = p.duplicate()
				p["calm"] = true  # (no buttress there: the first model of the list)
		out.append(KitHouse.of_logs(p, view) if logs else p)
	out.append_array(RoofLife.pieces(view))
	return out


## A wing with a low ridge that runs into a higher slope: the plan lays a whole valley where only the wing's peak meets it, which leaves a hole.
## -> what lies there instead: the slope, the peak that dies in it and the ridge up to it. []: this valley is right.
static func _ridge_in_slope(p: Dictionary, view: Array, slopes: Dictionary) -> Array:
	for way: String in ["ry", "rx"]:
		var on := Vector2(0.0, 1.0) if way == "ry" else Vector2(1.0, 0.0)  # along the wing, towards the viewer
		var side := Vector2(0.25, 0.0) if way == "ry" else Vector2(0.0, 0.25)
		if absf(slopes.get("%s %s" % [way, _place(p) + on + side], -INF) - p.z) > 0.1:
			continue
		var slope := p.duplicate()
		slope.id = ("rx" if way == "ry" else "ry") + "_mid"
		var peak := p.duplicate()
		peak.id = way + "_peak"
		peak.u += side.x
		peak.v += side.y
		var list: Array = [slope, peak]
		var caps := view.filter(func(o: Dictionary) -> bool: return String(o.id).begins_with(way + "_cap") and absf((_place(o) - _place(p)).cross(on)) < 0.1 and _place(o).distance_to(_place(p)) < 3.6)
		for far: float in [0.0, 1.0]:
			var heights := {}
			for c: Dictionary in caps:
				if heights.has(c.z) or view.any(func(o: Dictionary) -> bool: return String(o.id).begins_with(way + "_cap") and _place(o).distance_to(_place(p) + on * far) < 0.1):
					continue
				heights[c.z] = true
				var q := c.duplicate()
				q.id = way + "_cap"
				q.u = p.u + on.x * far
				q.v = p.v + on.y * far
				list.append(q)
		return list
	return []


## A dormer that would stand at a chimney's foot, moved along its slope to the nearest free cell. {}: there is none.
static func _clear_of(p: Dictionary, view: Array, stacks: Array) -> Dictionary:
	var way := Vector2(1.0, 0.0) if String(p.id).ends_with("_x") else Vector2(0.0, 1.0)
	var at := _place(p)
	for far: float in [1.0, -1.0, 2.0, -2.0, 3.0, -3.0]:
		var to := at + way * far
		var on := func(cell: Vector2, whole: bool) -> bool: return view.any(func(o: Dictionary) -> bool:
			return o.role == "roof" and String(o.id).begins_with("r" + String(p.id).right(1)) and not String(o.id).contains("cap") and not (whole and String(o.id).ends_with("_end")) and _place(o).distance_to(cell) < 0.1)
		if not on.call(to, true) or stacks.any(func(s: Vector2) -> bool: return s.distance_to(to) < 1.6):
			continue
		if view.any(func(o: Dictionary) -> bool: return not is_same(o, p) and String(o.id).begins_with("dormer") and _place(o).distance_to(to) < 1.6):
			continue
		var q := p.duplicate()
		q.u += way.x * far
		q.v += way.y * far
		return q
	return {}


## In the opened view ("inside"), a low wall that meets a full one goes up to it in steps.
static func steps(view: Array) -> Array:
	var ends := {}  # where a full wall ends
	for p: Dictionary in view:
		if p.role == "interior":
			var half := Vector2(0.0, 0.5) if int(p.dir[0]) != 0 else Vector2(0.5, 0.0)
			ends[(_place(p) + half).snapped(Vector2(0.5, 0.5))] = true
			ends[(_place(p) - half).snapped(Vector2(0.5, 0.5))] = true
	var out: Array = []
	for p: Dictionary in view:
		if p.role == "stub" and not String(p.id).begins_with("stub_door"):
			var east := int(p.dir[0]) != 0
			var left := Vector2(0.0, 0.5) if east else Vector2(-0.5, 0.0)  # (the model's left end)
			for side: String in ["l", "r"]:
				if ends.has((_place(p) + (left if side == "l" else -left)).snapped(Vector2(0.5, 0.5))):
					p = p.duplicate()
					p.id = "stub_step_%s_%s" % [side, String(p.id).right(1)]
					break
		out.append(p)
	return out
