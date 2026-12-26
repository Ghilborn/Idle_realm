extends RefCounted
## World rebuild: the pieces of the houses (kit.json, tools/world3d/kit/houses.py). Run from tests/run_tests.gd.

const KIT := "res://data/world3d/kit.json"
const FILES := "res://assets/world3d/kit/%s.glb"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: every row of the house kit has its model", every_row_has_its_model], ["world3d: house pieces beside each other meet", neighbours_meet]]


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
