extends SceneTree
## dev: godot --headless --path . --script res://tools/roof_ok_table.gd [-- --check] : writes data/roof_ok.json, the roof
## planner's verdict (BuildingShape.roofs_ok) for every L/T/U footprint a lot up to 20x16 can take, so cities do not plan roofs
## while they are laid out. Re-run after any change to roof_plan.gd or the roofs config. --check only compares.
const DIRS := 4

func _init() -> void:
	BuildingShape.set_layout_version(5)
	BuildingShape.compute_roofs = true
	var ok := {}
	var bad := {}
	var fs: Array[float] = [0.0, 0.25, 0.5, 0.75, 1.0]
	var seen := {}
	for shape in ["L", "T", "U", "Z", "plus", "offset"]:
		for w in range(5, 17):
			for d in range(5, 15):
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
								var short := key.md5_text().substr(0, 12)
								if BuildingShape.roofs_ok(parts):
									ok[short] = true
								else:
									bad[short] = true
	print("footprints ", seen.size(), " ok ", ok.size(), " bad ", bad.size())
	var f := FileAccess.open("res://data/roof_ok.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"_note": "tools/roof_ok_table.gd: md5 prefixes of normalised footprints whose roof the planner can make (ok) or not (bad); others are planned live", "ok": ok.keys(), "bad": bad.keys()}))
	f.close()
	quit()
