extends SceneTree
## Dev: how long making a world takes, and the first look at its parts (GENPROF=1 prints the phases).
##   GENPROF=1 Godot --headless --path . --script res://tools/prof_gen.gd -- --seed=7
func _initialize() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		if a.begins_with("--seed="):
			seed_value = int(a.substr(7))
	var cfg := GameData.load_json("res://data/world_gen.json")
	var t := Time.get_ticks_msec()
	var gen := WorldGenerator.new(seed_value, cfg)
	print("PROFGEN new world seed %d: %d ms" % [seed_value, Time.get_ticks_msec() - t])
	t = Time.get_ticks_msec()
	var n := 0
	for y in range(-40, 40):
		for x in range(-40, 40):
			n += gen.tile_at(Vector2i(x, y))
	print("PROFGEN 6400 tile_at at spawn: %d ms" % (Time.get_ticks_msec() - t))
	quit()
