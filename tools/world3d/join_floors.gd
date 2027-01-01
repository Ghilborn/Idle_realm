extends SceneTree
## Joins the floor boards of finished sets to one surface, for skins with a floor of clay (SetLibrary.WORN): same height, one colour, one picture
## over all; the stored light of the bake stays, read from the middle of each board, because its edges are dark. Run it again after a bake:
##   godot --headless --path . --script res://tools/world3d/join_floors.gd [-- <set> ...]     without names: every set that has such a skin
## Writes assets/world3d/sets/<set>/<set>_<plan>_joined.res, a MeshLibrary; its meta "made_from" is the md5 of the .glb (test "joined floors").

const BOARDS := [9, 11]  # oak, planks_old
const TINT := Color(1.0, 0.86, 0.70)  # the owner's picture 8 of 31 December 2026
const SPAN := 3.0  # units one adobe picture covers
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


static func _root(boss: PackedInt32Array, i: int) -> int:
	while boss[i] != i:
		i = boss[i]
	return i
