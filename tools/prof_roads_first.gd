extends SceneTree
## Dev: what the first road query costs (it routes the links round the origin), with the profile spans.
##   Godot --headless --path . --script res://tools/prof_roads_first.gd -- --seed=7
func _initialize() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.substr(7))
	var gen := WorldGenerator.new(seed_value, cfg)
	Prof.take()
	var t := Time.get_ticks_msec()
	gen.roads.is_road(Vector2i(0, 0))
	print("P first is_road(0,0): ", Time.get_ticks_msec() - t)
	var sp := Prof.take()
	for k in sp: print("P span ", k, " ", snappedf(sp[k], 0.1))
	quit()
