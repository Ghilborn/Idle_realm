extends SceneTree
## Pathfinding load in a busy city (roadmap 14.5): the home city with the hero at the plaza, its
## townsfolk streamed in round them (or, with --all, every townsperson of the city), run for
## --secs simulated seconds in each part of the day (Midday, Evening, Night) at 30 frames a second.
## --crowd=N adds N-1 more copies of every townsperson (14.9 will bring many more people).
## By default townsfolk off a 720x1280 screen round the hero run on their schedules without paths
## (roadmap 14.5); --noview keeps everyone on screen (paths for all), --nocache turns NavGrid off.
## Prints find_path calls per second, ms per call (mean, p95, max) and the worst frame.
##   Godot --headless --path . --script res://tools/prof_nav.gd -- --seed=7 --secs=60 [--all] [--crowd=4] [--noview] [--nocache]

const FPS := 30.0


func _initialize() -> void:
	var seed_value := 7
	var secs := 60.0
	var all := false
	var use_view := true  # townsfolk off a 720x1280 screen round the hero don't path (14.5)
	var crowd := 1  # extra copies of every townsperson (a stand-in for 14.9's fuller cities)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--secs="):
			secs = float(a.trim_prefix("--secs="))
		elif a == "--all":
			all = true
		elif a == "--noview":
			use_view = false
		elif a == "--nocache":
			NavGrid.enabled = false
		elif a.begins_with("--crowd="):
			crowd = int(a.trim_prefix("--crowd="))
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(seed_value, world_cfg)
	var world := WorldMap.new()
	world.setup(gen, world_cfg)
	root.add_child(world)
	var town := gen.town
	var at := town.plaza.get_center()
	if not gen.is_walkable(at):
		at = town.spawn_cell
	var st := SettlementStreamer.new()
	root.add_child(st)
	st.setup(world, town)
	world.update_around(at)
	st.flush()
	var npcs: Array[Npc] = []
	for n in world.get_children():
		if n is Npc:
			npcs.append(n)
	var streamed := npcs.size()
	if all:
		var have := {}
		for n in npcs:
			have[n.npc_name + str(n.home)] = true
		var i := 0
		for spec in town.npc_specs:
			if not have.has(String(spec.get("name", "")) + str(spec["home"])):
				var npc := Npc.new()
				world.add_child(npc)
				npc.setup(world, spec, hash([town.town_name, "npc", i]))
				npcs.append(npc)
			i += 1
	for k in range(1, crowd):
		var i := 0
		for spec in town.npc_specs:
			var npc := Npc.new()
			world.add_child(npc)
			npc.setup(world, spec, hash([town.town_name, "npc", i, k]))
			npcs.append(npc)
			i += 1
	print("prof_nav: seed %d, %d buildings, %d townsfolk in the city, %d streamed round the plaza, %d simulated" % [
		seed_value, town.buildings.size(), town.npc_specs.size(), streamed, npcs.size()])
	if use_view:
		var margin := GameData.num(TownsfolkSchedule.data(), "view_margin_px", 160.0)
		Npc.view = Rect2(world.map_to_local(at) - Vector2(360, 640), Vector2(720, 1280)).grow(margin)
		Npc.use_view = true
	GridPathfinder.profile = true
	var total_calls := 0
	var total_us := 0
	var all_samples := PackedInt64Array()
	for phase: String in ["Midday", "Evening", "Night"]:
		Npc.phase = phase
		GridPathfinder.prof_calls = 0
		GridPathfinder.prof_usec = 0
		GridPathfinder.prof_samples = PackedInt64Array()
		GridPathfinder.prof_edge = 0
		GridPathfinder.prof_cells = 0
		GridPathfinder.prof_build_usec = 0
		var worst_frame := 0
		var frames := int(secs * FPS)
		var t_all := Time.get_ticks_usec()
		for f in frames:
			var t0 := Time.get_ticks_usec()
			_doors(gen, npcs, phase == "Night")  # (SettlementStreamer.update_interiors; no SceneTree here)
			# (no st.step(): the population stays as streamed at the start, as in the before numbers)
			for n in npcs:
				n.step(1.0 / FPS)
			st.advance_offscreen(1.0 / FPS)
			worst_frame = maxi(worst_frame, Time.get_ticks_usec() - t0)
		var wall := Time.get_ticks_usec() - t_all
		var s := GridPathfinder.prof_samples.duplicate()
		s.sort()
		var p95 := s[int(s.size() * 0.95)] if s.size() > 0 else 0
		var mx := s[s.size() - 1] if s.size() > 0 else 0
		var mean := float(GridPathfinder.prof_usec) / maxf(1.0, GridPathfinder.prof_calls)
		print("  %-7s %5d calls, %5.1f calls/s, mean %6.3f ms, p95 %6.3f ms, max %6.2f ms; path ms per sim s %6.2f; worst frame %6.2f ms; all frames %.0f ms" % [
			phase, GridPathfinder.prof_calls, GridPathfinder.prof_calls / secs, mean / 1000.0, p95 / 1000.0, mx / 1000.0,
			GridPathfinder.prof_usec / 1000.0 / secs, worst_frame / 1000.0, wall / 1000.0])
		print("          edge-aware %d of %d calls, mean region %d cells, edge search reading the region %.0f%% of path time" % [
			GridPathfinder.prof_edge, GridPathfinder.prof_calls, GridPathfinder.prof_cells / maxi(1, GridPathfinder.prof_calls),
			100.0 * GridPathfinder.prof_build_usec / maxf(1.0, GridPathfinder.prof_usec)])
		var ghosts := npcs.filter(func(n: Npc) -> bool: return n.is_ghost()).size()
		print("          townsfolk off screen (no paths) at the end: %d of %d; queue: %s" % [ghosts, npcs.size(), PathQueue.of(gen).stats()])
		var ng := NavGrid.of(gen)
		print("          nav grid: %d chunks cached, %d built, %d dropped" % [ng.chunk_count(), ng.builds, ng.drops])
		total_calls += GridPathfinder.prof_calls
		total_us += GridPathfinder.prof_usec
		all_samples.append_array(GridPathfinder.prof_samples)
	all_samples.sort()
	print("  ALL     %5d calls, %5.1f calls/s, mean %6.3f ms, p95 %6.3f ms, path ms per sim s %6.2f" % [
		total_calls, total_calls / (secs * 3.0), float(total_us) / maxf(1.0, total_calls) / 1000.0,
		(all_samples[int(all_samples.size() * 0.95)] if all_samples.size() > 0 else 0) / 1000.0, total_us / 1000.0 / (secs * 3.0)])
	world.free()
	st.free()
	quit(0)


## What SettlementStreamer.update_interiors does each frame (it needs the SceneTree's groups).
func _doors(gen: WorldGenerator, npcs: Array[Npc], is_night: bool) -> void:
	gen.interiors.set_night(is_night)
	var occ := {}
	for n in npcs:
		occ[n.cell] = true
		if n.state == Walker.State.WALKING:
			occ[n.next_cell()] = true
	gen.interiors.set_occupied(occ, occ)
