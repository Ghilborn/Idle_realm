extends SceneTree
## dev: godot --headless --path . --script res://tools/roof_ok_table.gd [-- --check] : writes data/roof_ok.json, the roof
## planner's verdict (BuildingShape.roofs_ok) for every L/T/U footprint a lot up to 20x16 can take, so cities do not plan roofs
## while they are laid out. --wide [--part=0/4]: only the wide lots of layout version 9 (17 and 18 by 12 to 14), added to the table; the parts
## of a run at the same time each write build/roof_ok_<n>.json, and --join puts those into the table. Re-run after any change to roof_plan.gd or the roofs config. --check only compares.
const DIRS := 4

func _init() -> void:
	BuildingShape.set_layout_version(5)
	BuildingShape.compute_roofs = true
	var ok := {}
	var bad := {}
	var args := OS.get_cmdline_user_args()
	var wide := args.has("--wide")
	var part := Vector2i(0, 1)
	for a in args:
		if a.begins_with("--part="):
			part = Vector2i(int(a.trim_prefix("--part=").get_slice("/", 0)), int(a.get_slice("/", 1)))
	if wide and part.y <= 1:
		push_error("--wide needs --part=n/m, then --join")
		quit(1)
		return
	if args.has("--join"):
		var t: Dictionary = GameData.load_json("res://data/roof_ok.json")
		for i in 16:
			var more_file := "res://build/roof_ok_%d.json" % i
			if FileAccess.file_exists(more_file):
				var more: Dictionary = GameData.load_json(more_file)
				for k: String in ["ok", "bad"]:
					for short: String in more[k]:
						if not (t[k] as Array).has(short):
							(t[k] as Array).append(short)
		_write("res://data/roof_ok.json", t["ok"], t["bad"])
		return
	var fs: Array[float] = [0.0, 0.25, 0.5, 0.75, 1.0]
	var seen := {}
	for shape in ["L", "T", "U", "Z", "plus", "offset"]:
		for w in (range(17, 19) if wide else range(5, 17)):
			for d in (range(12, 15) if wide else range(5, 15)):
				for f in DIRS:
					var r := Rect2i(0, 0, w if f % 2 == 0 else d, d if f % 2 == 0 else w)
					var ls := BuildingShape.local_size(r, f)
					var m := BuildingShape.SMALL_L if shape == "L" else BuildingShape.min_size(shape)
					if ls.x < m.x or ls.y < m.y:
						continue
					for mirror in [false, true]:
						for f1 in fs:
							for f2 in fs:
								var made: Dictionary = BuildingShape._shape_of(shape, r, f, ls, mirror, f1, f2)
								var parts: Array[Rect2i] = []
								for p in made["parts"]:
									parts.append(p)
								var lo := Vector2i(1 << 20, 1 << 20)
								for p in parts:
									lo = Vector2i(mini(lo.x, p.position.x), mini(lo.y, p.position.y))
								var norm: Array[Rect2i] = []
								for p in parts:
									norm.append(Rect2i(p.position - lo, p.size))
								var key := str(norm)
								if seen.has(key):
									continue
								seen[key] = true
								if seen.size() % part.y != part.x:
									continue
								var short := key.md5_text().substr(0, 12)
								if BuildingShape.roofs_ok(parts):
									ok[short] = true
								else:
									bad[short] = true
	print("footprints ", seen.size(), " ok ", ok.size(), " bad ", bad.size())
	_write("res://build/roof_ok_%d.json" % part.x if part.y > 1 else "res://data/roof_ok.json", ok.keys(), bad.keys())


func _write(file: String, ok: Array, bad: Array) -> void:
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string(JSON.stringify({"_note": "tools/roof_ok_table.gd: md5 prefixes of normalised footprints whose roof the planner can make (ok) or not (bad); others are planned live", "ok": ok, "bad": bad}))
	f.close()
	quit()
