extends RefCounted
## World rebuild: the pieces of the houses (kit.json, tools/world3d/kit/houses.py). Run from tests/run_tests.gd.

const KIT := "res://data/world3d/kit.json"
const FILES := "res://assets/world3d/kit/%s.glb"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: every row of the house kit has its model", every_row_has_its_model], ["world3d: house pieces beside each other meet", neighbours_meet],
			["world3d: log houses in their own wood", log_houses_in_their_own_wood], ["world3d: chimney smoke goes with the roof", smoke_goes_with_the_roof],
			["world3d: no open corner under the eaves beside a gable", creases_end_at_the_eaves], ["world3d: the boards of a gable end over the corner of the house", boards_end_at_the_corner],
			["world3d: a castle building has a flat stone roof with nothing on it but chimneys", castle_roofs_are_bare]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _points(mesh: String) -> PackedVector3Array:
	var root := (load(FILES % mesh) as PackedScene).instantiate()
	var out: PackedVector3Array = ((root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh as Mesh).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	root.free()
	return out


func every_row_has_its_model() -> void:
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	var names := {}
	for table: String in ["pieces", "furniture", "floors"]:
		for id: String in kit[table]:
			var m: Variant = kit[table][id].mesh
			for one: String in (m if m is Array else [m]):
				names[one] = true
	names.erase("")
	names.erase("floor_earth")  # laid by KitHouse._earth, no file
	_check(names.size() > 700, "only %d models" % names.size())
	for n: String in names:
		_check(ResourceLoader.exists(FILES % n), "no file for " + n)


## Pieces that may stand beside each other reach both ends of their cell, and end at one height there.
func neighbours_meet() -> void:
	var groups := [["slate_steep_mid_"], ["slate_shallow_mid_"], ["slate_steep_eave_"], ["thatch_steep_mid_"], ["thatch_shallow_mid_"], ["thatch_steep_eave_"], ["clay_steep_mid_"], ["clay_shallow_mid_"], ["clay_steep_eave_"], ["log_shallow_slope_"]]
	for s: String in ["timber", "fieldstone", "sandstone", "castlestone", "adobe", "log"]:
		groups.append_array([[s + "_wall_", s + "_window_"], [s + "_upper_"], [s + "_plinth_"], [s + "_stub_"]])
	for g: Array in groups:
		var high := {-1: Vector2(INF, -INF), 1: Vector2(INF, -INF)}  # end of the cell -> the lowest and the highest top there
		var many := 0
		for f in DirAccess.get_files_at("res://assets/world3d/kit"):
			var n := f.trim_suffix(".glb.import")
			if not f.ends_with(".import") or not g.any(func(a: String) -> bool: return n.trim_prefix(a).length() == 1 or (a.ends_with("upper_") and n.trim_prefix(a + "window_").length() == 1)):
				continue
			many += 1
			var tops := {-1: -INF, 1: -INF}
			for p in _points(n):
				for side: int in tops:
					if absf(p.x * side - 0.5) < 0.04:
						tops[side] = maxf(tops[side], p.y)
			for side: int in tops:
				high[side] = Vector2(minf(high[side].x, tops[side]), maxf(high[side].y, tops[side]))
		_check(many >= 2, "%s: %d pieces" % [g[0], many])
		var low := minf(high[-1].x, high[1].x)
		_check(low > -INF and maxf(high[-1].y, high[1].y) - low < 0.05, "%s end at different heights: %s" % [g[0], high])


## A log house wears no plaster and no slate: its dormers have boards, and its porch the straw of its roof.
func log_houses_in_their_own_wood() -> void:
	var rows: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KIT)).pieces
	var view := [{"id": "rx_mid", "sheet": "kit4/roofs_steep_thatch", "role": "roof"}]
	for q: Array in [["porch_long3_L", "addons4_log", "porch_long3_straw_L"], ["lean_to2_R", "addons4_log", "lean_to2_straw_R"], ["dormer2_x", "roofs_steep_thatch", "dormer2_log_x"],
			["dormer_y", "roofs_steep_thatch", "dormer_log_y"], ["porch_steps_L", "addons4_log", "porch_steps_L"]]:
		var p := KitHouse.of_logs({"id": q[0], "sheet": "kit4/" + q[1], "role": "addon"}, view)
		_check(p.id == q[2], "%s became %s" % [q[0], p.id])
		_check(rows.has("%s/%s" % [q[1], p.id]), "no model for " + p.id)
	var kept := KitHouse.of_logs({"id": "porch_long3_L", "sheet": "kit4/addons4_log", "role": "addon"}, [])
	_check(kept.id == "porch_long3_L" and String(rows["addons4_log/porch_long3_L"].mesh).begins_with("log_"), "a porch in slate")


## The smoke goes with the roof that opens round the hero, and only there.
func smoke_goes_with_the_roof() -> void:
	var smoke := Vector3(3.0, 4.5, 3.0)
	_check(SetNode.beside_hole(smoke, 1.0, Vector3.ZERO) == 0.0, "smoke over an open roof")
	_check(SetNode.beside_hole(smoke, 0.0, Vector3.ZERO) == 1.0, "no smoke over a shut roof")
	_check(SetNode.beside_hole(smoke, 1.0, Vector3(9.0, 0.0, -9.0)) == 1.0, "no smoke far from the hole")
	# the dark blocks that back a straw roof go with it: a number of their own past that of their picture, which set_lit.gdshader looks for
	for end: String in KitHouse.LININGS:
		var c: Color = KitHouse._lining(KitHouse.LININGS[end]).arrays[Mesh.ARRAY_COLOR][0]
		_check(fposmod(c.a8 / 255.0 * 64.0, 1.0) > 0.72 and int(c.a8 / 255.0 * 64.0) == KitHouse.LININGS[end], "the lining%s of a roof stays in the air when the roof opens" % end)
	_check((load("res://shaders/world3d/set_lit.gdshader") as Shader).code.contains("fract(COLOR.a * 64.0) > 0.7"), "the shader does not know a lining")


## Where the eave of a wing starts at the gable of the main roof, one piece leads the valley between them down to it (KitHouse._crease_at_gable):
## in made-up corners both ways round, in every cover, and in every house of a city.
func creases_end_at_the_eaves() -> void:
	var rows: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KIT)).pieces
	for way: String in ["x", "y"]:
		var on := Vector2(0.0, 1.0) if way == "x" else Vector2(1.0, 0.0)  # along the wing's eave
		var eave := "ry_eave" if way == "x" else "rx_eave"
		for cover: String in ["steep", "shallow", "steep_thatch", "shallow_thatch", "steep_clay", "shallow_clay", "shallow_log"]:
			var row := func(id: String, at: Vector2) -> Dictionary: return {"id": id, "sheet": "kit4/roofs_" + cover, "role": "roof", "u": at.x, "v": at.y, "z": 83.5}
			var ids: Array = KitHouse.put_right([row.call("val_mid", Vector2(4.0, 4.0)), row.call("g%s_up0" % way, Vector2(4.5, 4.0) if way == "x" else Vector2(4.0, 4.5)), row.call(eave, Vector2(4.0, 4.0) + on),
				row.call(eave, Vector2(4.0, 4.0) + on * 2.0), row.call("val_mid", Vector2(3.0, 3.0)).merged({"z": 122.7}, true)], "", [], 1).map(func(o: Dictionary) -> String: return o.id)
			_check(ids == ["val_end_" + way] + (["val_lead"] if not cover.contains("_") else []) + ["g%s_up0" % way, eave + "_val", eave, "val_mid"], "%s, %s: %s" % [cover, way, ids])
			for id: String in ["val_end_" + way, eave + "_val"]:
				_check(rows.has("roofs_%s/%s" % [cover, id]), "no model for %s in %s" % [id, cover])
	var many := 0
	for b: Dictionary in WorldCache.shared(7, runner.get("_world_cfg")).town.buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)) or (b.get("parts", []) as Array).size() < 2:
			continue
		var full := BuildingKit.assemble(b, {"mode": "full"})
		var view := KitHouse.put_right(full, b.type, [], 1)
		for g: Dictionary in full:
			var way := String(g.id).substr(1, 1)
			if not String(g.id) in ["gx_up0", "gy_up0"] or not full.any(func(o: Dictionary) -> bool: return o.id == "val_mid" and absf(o.z - g.z) < 1.0 and _foot(g).distance_to(Vector2(o.u, o.v)) < 0.1):
				continue
			many += 1
			_check(view.any(func(o: Dictionary) -> bool: return o.id == "val_end_" + way and _foot(g).distance_to(Vector2(o.u, o.v)) < 0.1), "%s #%d has an open corner at %s" % [b.type, b.sid, _foot(g)])
	_check(many > 0, "no such corner in the whole city")


func _foot(g: Dictionary) -> Vector2:
	return Vector2(g.u, g.v) - (Vector2(0.5, 0.0) if String(g.id).begins_with("gx") else Vector2(0.0, 0.5))


## The far slope of a roof is never seen, only the board along its edge: at its foot it ends over the corner of the house as the camera sees it
## (level things go half as far down the picture as to the side, so what stands out from the wall counts as further along it). Where another roof
## goes on there it runs into its slates.
func boards_end_at_the_corner() -> void:
	for start: String in ["slate_steep", "slate_shallow", "thatch_steep", "thatch_shallow", "clay_steep", "clay_shallow", "log_shallow"]:
		for side: String in ["l", "r"]:
			var past := -INF
			for p in _points("%s_rim_foot_%s" % [start, side]):
				past = maxf(past, p.x * (1.0 if side == "r" else -1.0) + p.z - 0.5)
			_check(past < 0.17 and past > -0.1, "%s_rim_foot_%s ends %.2f past the corner" % [start, side, past])
	var board := {"id": "gy_dn0_rim", "sheet": "kit4/roofs_steep", "role": "roof", "u": 4.0, "v": 4.5, "z": 0.0}
	var eave := {"id": "rx_eave", "sheet": "kit4/roofs_steep", "role": "roof", "u": 3.0, "v": 4.0, "z": 0.0}
	_check(KitHouse.eave_beside(board, [board]).id == "gy_dn0_rim" and KitHouse.eave_beside(board, [board, eave]).id == "gy_dn0_rim_on", "a board stops short of the roof beside it")


## The owner, 2026-12-27: stone brick on the castle and on its smaller buildings, whatever their outline, and no things on top.
func castle_roofs_are_bare() -> void:
	KitHouse.begin()
	var many := 0
	for s: int in [9]:  # (its barracks and armoury turn a corner away from the camera)
		for b: Dictionary in WorldCache.shared(s, runner.get("_world_cfg")).town.buildings:
			if b.has("set") or bool(b.get("plot", false)) or KitHouse.style_of(b) != "castlestone":
				continue
			many += 1
			_check(bool(BuildingKit.look(b).get("k4_flat", false)), "world %d: the %s has a pitched roof" % [s, b.type])
			_check(KitHouse.lacks(b).is_empty(), "world %d: the %s lacks %s" % [s, b.type, KitHouse.lacks(b)])
			for p: Dictionary in RoofLife.pieces(BuildingKit.assemble(b, {"mode": "full"})):
				_check(String(p.id).begins_with("castle_bricks_") or p.id == "chimneyroof_castle", "world %d: a %s on the roof of the %s" % [s, p.id, b.type])
	_check(many >= 3, "only %d castle buildings" % many)
	BuildingKit.flat_corners = []
	BuildingKit.forget_looks()
