extends SceneTree
## Writes the kit tavern's plan (stages/stage_1.md, S1-20): what today's generator puts together for an 18 x 12 tavern in timber,
## its pieces per view and the furnished rooms.
##   godot --headless --path . --script res://tools/world3d/kit/plan.gd

const OUT := "res://data/world3d/kit/tavern.json"


func _initialize() -> void:
	var cfg: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string("res://data/building_kit.json")) as Dictionary).duplicate(true)
	cfg["kit4"]["type_styles"]["tavern"] = {"timber": 1.0}
	BuildingKit.use_config(cfg)
	var b := {"id": 1, "sid": 1, "type": "tavern", "rect": Rect2i(0, 0, 18, 12), "door": Vector2i(8, 11), "door_front": Vector2i(8, 12), "facing": "S",
		"stories": 1, "district": "market", "placeholder": true, "shape_version": BuildingShape.CURRENT}
	var out := {"about": "Made by tools/world3d/kit/plan.gd from today's generator: do not edit. A piece stands at u, v (cells) and z (pixels above the ground).",
		"size": [18, 12], "door": [8, 11], "views": {}}
	var ids := {}
	for view: Array in [["full", {"mode": "full"}], ["full_door", {"mode": "full", "door_open": true}],
			["inside", {"mode": "inside", "cut": func(_c: Vector2i, _d: Vector2i) -> bool: return true, "door_open": true}]]:
		var list: Array = []
		for p in BuildingKit.assemble(b, view[1]):
			var one := {"sheet": p.sheet, "id": p.id, "u": snappedf(p.u, 0.001), "v": snappedf(p.v, 0.001), "z": snappedf(p.z, 0.01), "role": p.role, "part": p.part}
			if p.has("dir") and p.dir is Vector2i:
				one["dir"] = [p.dir.x, p.dir.y]
			if p.has("cell") and p.cell is Vector2i:
				one["cell"] = [p.cell.x, p.cell.y]
			list.append(one)
			ids[String(p.sheet) + "/" + String(p.id)] = int(ids.get(String(p.sheet) + "/" + String(p.id), 0)) + 1
		out.views[view[0]] = list
	out["floor"] = InteriorView.floor_of(b)
	var best := {}
	var most := -1
	for s in range(5, 10):
		var lay: Dictionary = InteriorLayout.generate(b, s)
		var n := 0
		for p: Dictionary in lay.floors[0].furniture:
			n += 1
		print("seed ", s, " furniture ", n, " keys ", lay.keys(), " problems ", lay.get("problems", []))
		if n > most:
			most = n
			best = lay
			out["seed"] = s
	out["layout"] = _plain(best)
	out.layout.floors = [out.layout.floors[0]]
	out.layout.floors[0].furniture = _owner_room()
	out.layout.floors[0].stairs = []
	var flight: Array = []
	for f: Dictionary in best.floors:
		if f.get("flight") is Dictionary and not (f.flight as Dictionary).is_empty():
			flight.append(_plain(InteriorView.flight_pieces(b, f.flight)))
	out["flight"] = flight
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://data/world3d/kit"))
	var file := FileAccess.open(OUT, FileAccess.WRITE)
	file.store_string(JSON.stringify(out, "", false).replace("},{", "},\n{") + "\n")
	file.close()
	var names := ids.keys()
	names.sort()
	for i: String in names:
		print("ID ", i, " x", ids[i])
	print("KIT PLAN OK ", names.size(), " ids, floor ", out.floor)
	quit()


## The owner's room (their picture of 2026-12-24, on one floor), which today's generator cannot plan: the furniture of tavern_hearth
## in kit pieces, so that the comparison is between two ways of building and not between two rooms.
func _owner_room() -> Array:
	var set_: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/sets/tavern_hearth.json"))
	var out: Array = []
	for f: Dictionary in set_.front.floors[0].furniture:
		var p := {"tag": f.tag, "cell": f.cell, "size": f.size, "facing": f.facing}
		var c := Vector2i(f.cell[0], f.cell[1])
		match String(f.tag):
			"bar_counter":
				out.append({"tag": "bar_corner", "cell": [3, 2], "size": [1, 1], "facing": "S"})
				out.append({"tag": "bar_counter", "cell": [3, 0], "size": [1, 2], "facing": "W"})
				p.cell = [4, 2]
				p.size = [4, 1]
			"table":
				p.tag = "long_table" if f.size[1] == 4 else ("side_table" if f.size[0] == 2 else ("low_table" if c.x < 5 else "small_table"))
				if c == Vector2i(9, 2):
					p.tag = "bar_counter"
			"shelf":
				if c.x == 3:
					for x in [4, 6]:
						out.append({"tag": "shelf", "cell": [x, 0], "size": [2, 1], "facing": "S"})
					continue
			"bench":
				if c.x == 4:
					p.tag = "settle"
			"chair":
				if c.x == 3:
					p.tag = "armchair"
			"cooking_pot":
				p.cell = [0, 6]
				p.size = [1, 1]
			"crate":
				if c == Vector2i(12, 0):
					continue
		out.append(p)
	out.append({"tag": "bar_gate", "cell": [8, 2], "size": [1, 1], "facing": "S"})
	for x in range(10, 15):
		out.append({"tag": "room_wall", "cell": [x, 3], "size": [1, 1], "facing": "S", "edge": "N"})
	for c: Vector2i in [Vector2i(10, 2), Vector2i(13, 0), Vector2i(13, 2), Vector2i(15, 0), Vector2i(15, 1), Vector2i(15, 2)]:
		out.append({"tag": "room_wall", "cell": [c.x, c.y], "size": [1, 1], "facing": "E", "edge": "W"})
	out.append({"tag": "room_door", "cell": [13, 1], "size": [1, 1], "facing": "E", "edge": "W"})
	return out


## Vectors and rects become lists of numbers.
func _plain(v: Variant) -> Variant:
	if v is Dictionary:
		var d := {}
		for k: Variant in v:
			d[str(k)] = _plain(v[k])
		return d
	if v is Array or v is PackedInt32Array or v is PackedFloat32Array or v is PackedStringArray or v is PackedByteArray:
		var a: Array = []
		for x: Variant in v:
			a.append(_plain(x))
		return a
	if v is Vector2i or v is Vector2:
		return [v.x, v.y]
	if v is Rect2i:
		return [v.position.x, v.position.y, v.size.x, v.size.y]
	if v is Object or v is Callable:
		return null
	return v
