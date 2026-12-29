extends RefCounted
## World rebuild: every model is in the list of assets, so that nobody makes a second one of what there is (docs/plans/world_rebuild/assets). Run from tests/run_tests.gd.

const LIST := "res://docs/plans/world_rebuild/assets/"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: asset list: every model of the kit and the pieces is in it, and what it names is there", listed]]


func _rows(file: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var f := FileAccess.open(LIST + file, FileAccess.READ)
	if f == null:
		return out
	var head := f.get_csv_line()
	while not f.eof_reached():
		var line := f.get_csv_line()
		if line.size() == head.size():
			var r := {}
			for i in head.size():
				r[head[i]] = line[i]
			out.append(r)
	return out


func listed() -> void:
	var paths := {}
	var ids := {}
	for r in _rows("all.csv"):
		paths[r.path] = true
		ids[r.id] = true
	var missing: Array[String] = []
	for folder: String in ["assets/world3d/kit/", "assets/world3d/pieces/"]:
		for n in DirAccess.get_files_at("res://" + folder):
			if n.ends_with(".glb") and not paths.has(folder + n):
				missing.append(n)
	runner.call("_check", missing.is_empty(), "not in the asset list: %s. Look first whether there is one already: python tools/world3d/asset_list.py --find WORD; the steps are at the top of that file" % str(missing.slice(0, 8)))
	var inside := _rows("interior.csv")
	runner.call("_check", inside.size() >= 290, "the interior list has its rows (%d)" % inside.size())
	var use := {}
	for r in inside:
		runner.call("_check", ids.has(r.id), "interior.csv: no such model: %s" % r.id)
		if r.status in ["use", "plain"]:
			use[r.id] = true
	for r in inside:
		if r.instead != "":
			runner.call("_check", use.has(r.instead), "interior.csv: %s sends you to %s, which is not one to use" % [r.id, r.instead])
