extends SceneTree
## Which wall keys (MineWalls.key_at) occur in generated mine and cave levels. Writes them into data/mine_walls.json.
##   Godot --headless --path . --script res://tools/mine_wall_keys.gd -- [--seeds=40] [--write]
const ML := preload("res://scripts/world/mine_layout.gd")


func _init() -> void:
	var seeds := 40
	var write := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="): seeds = int(a.trim_prefix("--seeds="))
		elif a == "--write": write = true
	var counts := {}
	var levels_n := 0
	for kind in ["mine", "cave"]:
		for sd in range(1, seeds + 1):
			for lvl in range(1, 5):
				var lay := ML.generate(sd, kind, lvl, 4)
				if int(lay.get("violations", 1)) != 0:
					continue
				levels_n += 1
				var fc: Dictionary = lay["floor_cells"]
				var seen := {}
				for c: Vector2i in fc:
					for dy in range(-2, 2):
						for dx in range(-2, 2):
							var k := Vector2i(c.x + dx, c.y + dy)
							if seen.has(k):
								continue
							seen[k] = true
							var key := MineWalls.key_at(fc, k)
							if MineWalls.key_has_wall(key):
								counts[key] = int(counts.get(key, 0)) + 1
	var keys: Array = counts.keys()
	keys.sort()
	print("levels ", levels_n, " keys ", keys.size())
	var rare := 0
	for k in keys:
		if int(counts[k]) < 5:
			rare += 1
	print("keys seen under 5 times: ", rare)
	if write:
		var cfg := MineWalls.config().duplicate(true)
		cfg["keys"] = keys
		var f := FileAccess.open("res://data/mine_walls.json", FileAccess.WRITE)
		f.store_string(JSON.stringify(cfg, "\t"))
		f.close()
		print("written")
	quit()
