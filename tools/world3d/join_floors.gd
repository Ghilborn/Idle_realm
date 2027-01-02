extends SceneTree
## Joins the floor boards of finished sets to one surface, for skins with a floor of clay (SetLibrary.WORN): same height, one colour, one picture
## over all; the stored light of the bake stays, read from the middle of each board, because its edges are dark. Run it again after a bake:
##   godot --headless --path . --script res://tools/world3d/join_floors.gd [-- <set> ...]     without names: every set that has such a skin
## Writes assets/world3d/sets/<set>/<set>_<plan>_joined.res, a MeshLibrary; its meta "made_from" is the md5 of the .glb (test "joined floors").

const BOARDS := [9, 11]  # oak, planks_old
const TINT := Color(1.0, 0.86, 0.70)  # the owner's picture 8 of 31 December 2026
const SPAN := 3.0  # units one adobe picture covers
const WALL := 5
const TIMBER := 8  # dark_oak: the frame before the plaster outside. Clay houses have none (the owner, 2 January 2027: "no beams"); what frames a window or the door stays, in oak
const OVER := 0.010  # how far a board reaches over the gap to the next


func _initialize() -> void:
	var ids := Array(OS.get_cmdline_user_args())
	if ids.is_empty():
		ids = Array(DirAccess.get_files_at("res://data/world3d/sets")).map(func(f: String) -> String: return f.get_basename())
	for id: String in ids:
		for skin: String in SetLibrary.WORN:
			if SetLibrary.wears(id, skin):
				for plan: String in ["front", "back"]:
					_make(id, plan, SetLibrary.WORN[skin])
	quit()


func _make(id: String, plan: String, layer: int) -> void:
	var glb := SetLibrary.FILES % [id, "%s_%s.glb" % [id, plan]]
	if not ResourceLoader.exists(glb):
		return
	var out := MeshLibrary.new()
	for p in SetLibrary.parts(id, plan):
		if p.name in ["front_wall", "up_front"]:
			var k := out.get_last_unused_item_id()
			out.create_item(k)
			out.set_item_name(k, p.name)
			out.set_item_mesh(k, unframed(p.mesh, Vector2(SetLibrary.info(id)[plan].door[0], SetLibrary.info(id)[plan].door[1]), float(SetLibrary.info(id).storey)))
			continue
		var high: float = {"in_floor": 0.0, "up_in_room": float(SetLibrary.info(id).get("storey", 0.0))}.get(p.name, -1.0)
		if high < 0.0 or p.name == "up_in_room" and int(SetLibrary.info(id).get("stories", 1)) < 2:
			continue
		var n := out.get_last_unused_item_id()
		out.create_item(n)
		out.set_item_name(n, p.name)
		out.set_item_mesh(n, join(p.mesh, high, layer))
	out.set_meta("made_from", FileAccess.get_md5(glb))
	var err := ResourceSaver.save(out, SetLibrary.floors_file(id, plan), ResourceSaver.FLAG_COMPRESS)
	print("%s %s: %d floors joined%s" % [id, plan, out.get_item_list().size(), "" if err == OK else ", NOT SAVED"])


## `high`: the floor's height. Boards are what faces up there, in one of the layers of BOARDS.
static func join(mesh: Mesh, high: float, layer: int) -> ArrayMesh:
	var a := mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var up: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var light: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var boss := PackedInt32Array(range(v.size()))
	for t in range(0, ix.size(), 3):
		for k in [1, 2]:
			boss[_root(boss, ix[t + k])] = _root(boss, ix[t])
	var isle := PackedInt32Array()  # what hangs together in the stored light too
	for i in v.size():
		isle.append(_root(boss, i))
	var seen := {}
	for i in v.size():  # corners the export has split
		if up[i].y > 0.9:
			var at := v[i].snapped(Vector3.ONE * 0.0005)
			if seen.has(at):
				boss[_root(boss, i)] = _root(boss, seen[at])
			seen[at] = i
	var boards := {}
	for i in v.size():
		if int(c[i].a * 64.0) in BOARDS and up[i].y > 0.9 and v[i].y > high - 0.025 and v[i].y < high + 0.06:
			var r := _root(boss, i)
			if not boards.has(r):
				boards[r] = []
			boards[r].append(i)
	var was := v.duplicate()
	var shone := light.duplicate()
	for r: int in boards:
		var lo := Vector3.INF
		var hi := -Vector3.INF
		for i: int in boards[r]:
			lo = lo.min(was[i])
			hi = hi.max(was[i])
		if minf(hi.x - lo.x, hi.z - lo.z) < 0.08:  # (a sill or a strip, no board)
			continue
		var thin := 2 if hi.z - lo.z < hi.x - lo.x else 0
		var top := high + (0.004 if high == 0.0 else 0.024)
		for i: int in boards[r]:
			var far := i  # the corner straight across the board
			for o: int in boards[r]:
				if isle[o] == isle[i] and absf(was[o][2 - thin] - was[i][2 - thin]) < 0.002 and absf(was[o][thin] - was[i][thin]) > absf(was[far][thin] - was[i][thin]):
					far = o
			light[i] = shone[i].lerp(shone[far], 0.4)
			for ax: int in [0, 2]:
				v[i][ax] += -OVER if was[i][ax] < lo[ax] + 0.002 else OVER if was[i][ax] > hi[ax] - 0.002 else 0.0
			v[i].y = top
			up[i] = Vector3.UP
			uv[i] = Vector2(v[i].x, v[i].z) / SPAN
			c[i] = Color(TINT, (layer + 0.5) / 64.0)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = up
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_TEX_UV2] = light
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return out



## The wall without its timber frame. A piece that frames a pane or stands beside the door (`door`: its cell) becomes oak; the long beams
## where the upper storey begins (`high`) become a ledge of clay.
static func unframed(mesh: Mesh, door: Vector2, high: float) -> ArrayMesh:
	var a := mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var boss := PackedInt32Array(range(v.size()))
	var same := {}
	for i in v.size():  # corners the export has split
		var at := [v[i].snapped(Vector3.ONE * 0.001), int(c[i].a * 64.0)]
		if same.has(at):
			boss[_root(boss, i)] = _root(boss, same[at])
		same[at] = i
	for t in range(0, ix.size(), 3):
		for k in [1, 2]:
			boss[_root(boss, ix[t + k])] = _root(boss, ix[t])
	var boxes := {}  # piece -> its box
	var panes: Array[AABB] = []
	for i in v.size():
		var r := _root(boss, i)
		if int(c[i].a * 64.0) in [TIMBER, 62]:
			boxes[r] = (boxes[r] as AABB).expand(v[i]) if boxes.has(r) else AABB(v[i], Vector3.ZERO)
	for r: int in boxes:
		if int(c[r].a * 64.0) == 62 and boxes[r].size.y > 0.3:
			panes.append((boxes[r] as AABB).grow(0.17))
	panes.append(AABB(Vector3(door.x - 0.35, -0.2, door.y - 0.6), Vector3(1.7, 2.9, 2.2)))
	var stays := {}
	var ledge := {}  # the beam under the storey that juts out covers the joint of the two walls: it stays as a ledge of clay
	for r: int in boxes:
		var b: AABB = boxes[r]
		if int(c[r].a * 64.0) == TIMBER and b.size.y < 0.45 and maxf(b.size.x, b.size.z) > 2.0:
			if absf(b.get_center().y - high) < 0.45:
				ledge[r] = true
		if int(c[r].a * 64.0) == TIMBER and panes.any(func(p: AABB) -> bool: return p.encloses(boxes[r])):
			stays[r] = true
	var left := PackedInt32Array()
	for t in range(0, ix.size(), 3):
		if int(c[ix[t]].a * 64.0) != TIMBER or stays.has(_root(boss, ix[t])) or ledge.has(_root(boss, ix[t])):
			left.append_array([ix[t], ix[t + 1], ix[t + 2]])
	for i in v.size():
		if int(c[i].a * 64.0) == TIMBER:
			c[i] = Color(c[i], (WALL + 0.5) / 64.0) if ledge.has(_root(boss, i)) else Color(c[i] * Color(0.62, 0.53, 0.46), 9.5 / 64.0)
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_INDEX] = left
	print("  %d of %d triangles, %d frames stay" % [left.size() / 3, ix.size() / 3, stays.size()])
	var st := SurfaceTool.new()  # (without the corners nobody uses now)
	var whole := ArrayMesh.new()
	whole.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	st.create_from(whole, 0)
	st.deindex()
	st.index()
	return st.commit()


static func _root(boss: PackedInt32Array, i: int) -> int:
	while boss[i] != i:
		i = boss[i]
	return i
