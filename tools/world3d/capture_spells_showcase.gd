extends SceneTree
## Captures 22 FPS animated showcases + peak stills + cost deltas for ALL 7 new reusable
## spell kinds (burst, ground_ring, beam, shield, rain, summon, heal) plus Melee Blows
## (weapon trail, material hit sparks, fall dust) on the real Night Town Street with the 3D Hero!
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --fixed-fps 22 \
##     --script res://tools/world3d/capture_spells_showcase.gd -- --view3d=1 --seed=7 --nosave --out=<dir> [--only=burst,beam]

const READY_FRAMES := 10
const GIVE_UP := 150.0


func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _out_dir() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			return a.get_slice("=", 1)
	return ProjectSettings.globalize_path("user://spells_showcase_v1")


func _only_list() -> Array[String]:
	var out: Array[String] = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			for tok in a.get_slice("=", 1).split(",", false):
				out.append(tok.strip_edges())
	return out


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var only := _only_list()
	DirAccess.make_dir_recursive_absolute(base)

	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame

	var m := current_scene
	var hero: Hero = m.hero
	var view: World3DView = m.view3d
	await create_timer(1.5).timeout
	hero.set_process(false)
	for child in m.world.get_children():
		if child is Walker or child is Animal:
			child.set_process(false)
	for layer in view.layers:
		if layer is AmbientLife:
			layer.set_process(false)
			layer.visible = false
	m.hud.visible = false

	# Real Night Town Street (22:00) with crisp streetlamp & Hero framing.
	var cell := _walkable(m.generator, Vector2i(18, -10))
	hero.teleport(cell)
	hero.life.day_offset = World3DView.share_of(22.0) * float(Life.data()["day_seconds"]) - hero.clock
	(m.camera as Camera2D).reset_smoothing()

	var until := Time.get_ticks_msec() + int(GIVE_UP * 1000.0)
	var ready := false
	while not ready and Time.get_ticks_msec() < until:
		await process_frame
		ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)

	view.ground.grass.work(Vector2(hero.cell), 0)
	Quality3D.apply(2, root, view.clock, view.grid)
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X
	for _i in READY_FRAMES:
		await process_frame

	var stats := {}
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(base + "/baseline_off.png")
	stats["off"] = _perf()

	var fx := CombatFx.new()
	fx.name = "CombatFx"
	fx.setup(view)
	view.add_child(fx)

	var hpos := view.place_of(hero)
	var cast_hand := hpos + Vector3(-0.65, 1.18, 0.28)
	var target_mid := hpos + Vector3(-2.65, 0.0, 1.35)
	var target_far := hpos + Vector3(-4.45, 1.05, 2.25)

	# Pre-warm ALL spell & blow shaders so every recorded frame has 0 shader-compile hitches!
	fx.spawn_spell("flamestroke", cast_hand, target_mid)
	fx.spawn_spell("frost_nova", hpos, hpos)
	fx.spawn_spell("lightning_bolt", cast_hand, target_far)
	fx.spawn_spell("mage_armour", hpos, hpos)
	fx.spawn_spell("meteor_rain", cast_hand, target_mid)
	fx.spawn_spell("summon_skeleton", cast_hand, target_mid)
	fx.spawn_spell("heal", hpos, hpos)
	fx.spawn_weapon_trail(hpos + Vector3(0.0, 1.05, 0.0), -1.1)
	fx.spawn_hit_sparks(hpos + Vector3(-1.3, 1.05, 0.6), Vector3(1.0, 0.3, -0.5), "metal")
	fx.spawn_hit_sparks(hpos + Vector3(-1.3, 1.05, 0.6), Vector3(1.0, 0.3, -0.5), "magic")
	fx.spawn_hit_sparks(hpos + Vector3(-1.3, 1.05, 0.6), Vector3(1.0, 0.3, -0.5), "bone")
	fx.spawn_fall_dust(target_mid, 1.0)
	for _w in 6:
		fx.step(0.06)
		await process_frame
	fx.clear_effects()
	for _w in 4:
		await process_frame

	var dt := 1.0 / 22.0

	# --- 1. BURST (Flamestrike) ---
	if only.is_empty() or "burst" in only:
		stats["burst"] = await _capture_seq(fx, base, "burst", 34, 9, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("flamestroke", cast_hand, target_mid)
			elif f > 2:
				fx.step(dt)
		)

	# --- 2. GROUND RING (Frost Nova) ---
	if only.is_empty() or "ground_ring" in only:
		stats["ground_ring"] = await _capture_seq(fx, base, "ground_ring", 34, 11, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("frost_nova", hpos, hpos)
			elif f > 2:
				fx.step(dt)
		)

	# --- 3. BEAM (Lightning Bolt) ---
	if only.is_empty() or "beam" in only:
		stats["beam"] = await _capture_seq(fx, base, "beam", 28, 7, func(f: int) -> void:
			if f == 2 or f == 15:
				fx.spawn_spell("lightning_bolt", cast_hand, target_far)
			elif f > 2:
				fx.step(dt)
		)

	# --- 4. SHIELD (Mage Armour) ---
	if only.is_empty() or "shield" in only:
		stats["shield"] = await _capture_seq(fx, base, "shield", 36, 15, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("mage_armour", hpos, hpos, {"life": 1.35})
			elif f > 2:
				fx.step(dt)
		)

	# --- 5. RAIN (Meteor Rain) ---
	if only.is_empty() or "rain" in only:
		stats["rain"] = await _capture_seq(fx, base, "rain", 36, 16, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("meteor_rain", cast_hand, target_mid)
			elif f > 2:
				fx.step(dt)
		)

	# --- 6. SUMMON (Summon Skeleton Ritual) ---
	if only.is_empty() or "summon" in only:
		stats["summon"] = await _capture_seq(fx, base, "summon", 36, 19, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("summon_skeleton", cast_hand, target_mid)
			elif f > 2:
				fx.step(dt)
		)

	# --- 7. HEAL (Heal) ---
	if only.is_empty() or "heal" in only:
		stats["heal"] = await _capture_seq(fx, base, "heal", 36, 15, func(f: int) -> void:
			if f == 2:
				fx.spawn_spell("heal", hpos, hpos)
			elif f > 2:
				fx.step(dt)
		)

	# --- 8. MELEE BLOWS (Weapon Slash + Material Hit Sparks + Fall Dust) ---
	if only.is_empty() or "melee" in only:
		var slash_pos := hpos + Vector3(0.0, 1.08, 0.0)
		var hit_pos := hpos + Vector3(-1.35, 1.05, 0.65)
		var blow_dir := Vector3(-1.0, 0.35, 0.5).normalized()
		stats["melee"] = await _capture_seq(fx, base, "melee", 36, 7, func(f: int) -> void:
			if f == 2:
				fx.spawn_weapon_trail(slash_pos, -1.05, {"scale": 1.15})
			elif f == 5:
				fx.spawn_hit_sparks(hit_pos, blow_dir, "metal", {"scale": 1.2})
			elif f == 13:
				fx.spawn_weapon_trail(slash_pos, -1.25, {"scale": 1.15, "mid_color": "98d6ff", "edge_color": "3c78ff"})
				fx.spawn_hit_sparks(hit_pos + Vector3(-0.3, 0.0, 0.2), blow_dir, "magic", {"scale": 1.2})
			elif f == 20:
				fx.spawn_hit_sparks(hit_pos + Vector3(-0.5, -0.1, 0.3), blow_dir, "bone", {"scale": 1.25})
				fx.spawn_fall_dust(hpos + Vector3(-1.85, 0.0, 0.90), 1.18)
			if f > 2:
				fx.step(dt)
		)

	fx.clear_effects()
	fx.queue_free()

	var fjson := FileAccess.open(base + "/spells_stats.json", FileAccess.WRITE)
	fjson.store_string(JSON.stringify(stats, "  "))
	fjson.close()
	print("SPELLS_SHOWCASE_DONE ", JSON.stringify(stats))
	quit()


func _capture_seq(fx: CombatFx, base: String, tag: String, frames: int, peak_f: int, step_fn: Callable) -> Dictionary:
	var dir := base + "/frames_" + tag
	DirAccess.make_dir_recursive_absolute(dir)
	var imgs: Array[Image] = []
	var cost := {}
	for f in frames:
		step_fn.call(f)
		await process_frame
		await RenderingServer.frame_post_draw
		imgs.append(root.get_texture().get_image())
		if f == peak_f:
			cost = _perf()
	for f in imgs.size():
		imgs[f].save_png("%s/f_%03d.png" % [dir, f])
	imgs[clampi(peak_f, 0, imgs.size() - 1)].save_png("%s/%s_peak.png" % [base, tag])
	var late_f := clampi(peak_f + 16, 0, imgs.size() - 1)
	imgs[late_f].save_png("%s/%s_late.png" % [base, tag])
	imgs.clear()
	fx.clear_effects()
	for _i in 3:
		await process_frame
	return cost


func _perf() -> Dictionary:
	return {
		"tris": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		"draws": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
	}


func _walkable(gen: WorldGenerator, at: Vector2i) -> Vector2i:
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at
