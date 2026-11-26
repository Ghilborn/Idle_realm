extends SceneTree
## Timing of GridPathfinder.coarse_waypoint, the hero's long way-round search (Hero._travel tries
## the tiers [4,24], [8,40], [16,64] in turn). Prints ms per tier call for some far trips, cold and
## warm (a second call, cache filled).
##   Godot --headless --path . --script res://tools/prof_coarse.gd -- [--seeds=2,7] [--skip-slow]

const TIERS := [[4, 24], [8, 40], [16, 64]]
const HOP_TILES := 32.0


func _initialize() -> void:
	var seeds: Array = [2, 7]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = []
			for s in a.trim_prefix("--seeds=").split(","):
				seeds.append(int(s))
	var cfg := GameData.load_json("res://data/world_gen.json")
	var worst := 0.0
	for s: int in seeds:
		var gen := WorldGenerator.new(s, cfg)
		# (the home city's ground is laid out lazily on first sight; the game has it by the time a hero
		# travels, so it is not part of what is timed)
		var t_warm := Time.get_ticks_usec()
		var wr: Rect2i = gen.town.wall_rect.grow(40)
		for y in range(wr.position.y, wr.end.y, 3):
			for x in range(wr.position.x, wr.end.x, 3):
				gen.tile_at(Vector2i(x, y))
		print("seed %d: city warm-up %.0f ms" % [s, float(Time.get_ticks_usec() - t_warm) / 1000.0])
		var trips := trips_for(gen, s)
		for t: Array in trips:
			var line := "seed %d %s -> %s:" % [s, t[0], t[1]]
			for tier: Array in TIERS:
				var t0 := Time.get_ticks_usec()
				var way := GridPathfinder.coarse_waypoint(gen, t[0], t[1], HOP_TILES * (1.0 + float(tier[0]) / 8.0), tier[0], tier[1])
				var cold := float(Time.get_ticks_usec() - t0) / 1000.0
				t0 = Time.get_ticks_usec()
				GridPathfinder.coarse_waypoint(gen, t[0], t[1], HOP_TILES * (1.0 + float(tier[0]) / 8.0), tier[0], tier[1])
				var warm := float(Time.get_ticks_usec() - t0) / 1000.0
				worst = maxf(worst, cold)
				line += "  [%d,%d] %.1f/%.1f ms %s" % [tier[0], tier[1], cold, warm, "none" if way == Vector2i(-99999, -99999) else str(way)]
			print(line)
	print("worst cold call: %.1f ms" % worst)
	quit()


static func trips_for(gen: WorldGenerator, s: int) -> Array:
	var out: Array = []
	if s == 2:
		out.append([Vector2i(-40, -61), Vector2i(-124, -324)])
		out.append([Vector2i(-133, -389), Vector2i(38, -300)])
	var c: Vector2i = gen.town.spawn_cell
	for d: Vector2i in [Vector2i(300, 0), Vector2i(-250, 200), Vector2i(0, -350), Vector2i(150, 400)]:
		out.append([c, c + d])
	return out
