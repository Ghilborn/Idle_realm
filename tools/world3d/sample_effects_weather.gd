extends SceneTree
## Sample capture & Medium-tier cost probe for Job 1 (fire bolt at night) and Job 2 (rain at night
## in a town street). Runs the real 3D game at 1080x1920 on quality step 2 (Medium) and prints
## exact triangle & draw-call costs with each effect OFF and ON.
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --script res://tools/world3d/sample_effects_weather.gd -- --view3d=1 --nosave [--mode=all|bolt|rain] [--ver=v1] [--seed=7] [--cell=-14,16]

const READY_FRAMES := 14
const GIVE_UP := 150.0

var _o := {
	"mode": "all",
	"ver": "v1",
	"seed": "7",
	"hour": "22",
	"step": "2",
	"cell": "-14,16",
	"out_dir": "build/world3d/samples",
}


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var eq := a.find("=")
			if eq >= 0:
				_o[a.substr(2, eq - 2)] = a.substr(eq + 1)
			else:
				_o[a.substr(2)] = "1"
	Settings._load().set_value("game", "graphics_quality", int(_o.step))
	_run.call_deferred()


func _run() -> void:
	seed(int(_o.seed))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://" + String(_o.out_dir)))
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

	var cell := _walkable(m.generator, String(_o.cell))
	hero.teleport(cell)
	hero.life.day_offset = World3DView.share_of(float(_o.hour)) * float(Life.data()["day_seconds"]) - hero.clock
	(m.camera as Camera2D).reset_smoothing()

	var t0 := Time.get_ticks_msec()
	var until := t0 + int(GIVE_UP * 1000.0)
	var ready := false
	while not ready and Time.get_ticks_msec() < until:
		await process_frame
		ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)
	print("SAMPLE ready in %.1f s at cell %s (seed %d)" % [(Time.get_ticks_msec() - t0) / 1000.0, hero.cell, m.world_seed])

	var base_zoom: Vector2 = (m.camera as Camera2D).zoom
	var out_dir := ProjectSettings.globalize_path("res://" + String(_o.out_dir))
	var ver := String(_o.ver)

	# --- JOB 1: ONE FIRE BOLT AT NIGHT ---
	if _o.mode in ["all", "bolt"]:
		(m.camera as Camera2D).offset = Vector2.ZERO
		(m.camera as Camera2D).zoom = base_zoom
		await _settle(view, hero)
		await _capture_sharp(out_dir + "/fire_bolt_%s_off.png" % ver, "fire_bolt OFF (Medium)")

		var combat_fx := CombatFx.new()
		combat_fx.name = "CombatFx"
		combat_fx.setup(view)
		view.add_child(combat_fx)

		var hpos := view.place_of(hero)
		# Cast outward from in front of the hero across the open cobblestone street (completely unobstructed!).
		var start_p := hpos + Vector3(-0.9, 1.15, 0.35)
		var end_p := hpos + Vector3(-4.6, 1.02, 2.15)
		if _o.cell != "18,-10":
			var span := _open_lane(m.generator, hero.cell, hpos)
			start_p = span[0]
			end_p = span[1]

		# 1a. 1080x1920 Mid-flight shot + exact same-scene OFF/ON cost toggle
		var bolt := combat_fx.spawn_spell("fireball", start_p, end_p, {"fly_time": 0.65})
		for _i in 18:
			combat_fx.step(0.02)
			await process_frame
		var fly_stats := await _capture_sharp(out_dir + "/fire_bolt_%s_fly.png" % ver, "fire_bolt FLY (Medium)")
		combat_fx.visible = false
		var fly_off := await _measure_medium(view)
		combat_fx.visible = true
		print("COST fire_bolt_fly: OFF tris=%d draws=%d | ON tris=%d draws=%d | DELTA tris=%+d draws=%+d" % [
			fly_off.tris, fly_off.draws, fly_stats.tris, fly_stats.draws,
			fly_stats.tris - fly_off.tris, fly_stats.draws - fly_off.draws
		])

		# 1b. Close-up shot (zoom 2.8x) centered directly on the flying fire bolt
		var d3 := bolt.pos - hpos
		(m.camera as Camera2D).offset = Vector2((d3.x - d3.z) * 32.0, (d3.x + d3.z) * 16.0 - d3.y * Iso3D.PX_UP)
		(m.camera as Camera2D).zoom = base_zoom * 2.8
		for _i in 4:
			combat_fx.step(0.008)
			await process_frame
		await _capture_sharp(out_dir + "/fire_bolt_%s_closeup.png" % ver, "fire_bolt CLOSEUP")

		# 1c. 1080x1920 Impact flare & scorch crater shot + exact same-scene OFF/ON cost toggle
		(m.camera as Camera2D).offset = Vector2.ZERO
		(m.camera as Camera2D).zoom = base_zoom
		while not bolt.impacted:
			combat_fx.step(0.02)
			await process_frame
		for _i in 4:
			combat_fx.step(0.02)
			await process_frame
		var imp_stats := await _capture_sharp(out_dir + "/fire_bolt_%s_impact.png" % ver, "fire_bolt IMPACT (Medium)")
		combat_fx.visible = false
		var imp_off := await _measure_medium(view)
		combat_fx.visible = true
		print("COST fire_bolt_impact: OFF tris=%d draws=%d | ON tris=%d draws=%d | DELTA tris=%+d draws=%+d" % [
			imp_off.tris, imp_off.draws, imp_stats.tris, imp_stats.draws,
			imp_stats.tris - imp_off.tris, imp_stats.draws - imp_off.draws
		])

		combat_fx.clear_effects()
		combat_fx.queue_free()
		for _i in 6:
			await process_frame

	# --- JOB 2: RAIN AT NIGHT IN A TOWN STREET ---
	if _o.mode in ["all", "rain"]:
		(m.camera as Camera2D).offset = Vector2.ZERO
		(m.camera as Camera2D).zoom = base_zoom
		await _settle(view, hero)
		await _capture_sharp(out_dir + "/rain_street_%s_off.png" % ver, "rain_street OFF (Medium)")

		var weather := Weather3D.new()
		weather.name = "Weather3D"
		weather.setup(view)
		view.add_child(weather)
		weather.forced_kind = "rain"
		weather.set_weather("rain", true)
		var base_light := view.clock.at(float(_o.hour))
		view.clock.apply(weather.dim(base_light))

		for _i in 18:
			weather.step(0.033)
			await process_frame
		var rain_on := await _capture_sharp(out_dir + "/rain_street_%s_on.png" % ver, "rain_street ON (Medium)")
		weather.visible = false
		var rain_off := await _measure_medium(view)
		weather.visible = true
		print("COST rain_street: OFF tris=%d draws=%d | ON tris=%d draws=%d | DELTA tris=%+d draws=%+d" % [
			rain_off.tris, rain_off.draws, rain_on.tris, rain_on.draws,
			rain_on.tris - rain_off.tris, rain_on.draws - rain_off.draws
		])

		# Close-up shot (zoom 2.35x) focused on the wet cobblestones mirroring lamps, splashes & lit rain
		(m.camera as Camera2D).offset = Vector2(0.0, -25.0)
		(m.camera as Camera2D).zoom = base_zoom * 2.35
		for _i in 8:
			weather.step(0.033)
			await process_frame
		await _capture_sharp(out_dir + "/rain_street_%s_closeup.png" % ver, "rain_street CLOSEUP")

		weather.queue_free()
		for _i in 4:
			await process_frame

	quit()


func _measure_medium(view: World3DView) -> Dictionary:
	Quality3D.apply(int(_o.step), root, view.clock, view.grid)
	for _i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	return {
		"draws": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
		"tris": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
	}


func _open_lane(gen: WorldGenerator, center: Vector2i, hpos: Vector3) -> Array:
	var best_dir := Vector2i(1, 0)
	var best_score := -1
	var best_neg := 1
	var best_pos := 1
	for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, -1)]:
		var n_neg := 0
		var n_pos := 0
		for k in range(1, 5):
			if gen.is_walkable(center - d * k):
				n_neg = k
			else:
				break
		for k in range(1, 5):
			if gen.is_walkable(center + d * k):
				n_pos = k
			else:
				break
		var score := n_neg + n_pos
		if score > best_score:
			best_score = score
			best_dir = d
			best_neg = n_neg
			best_pos = n_pos
	var a_off := Vector3(-best_dir.x * maxi(best_neg - 1, 1), 1.15, -best_dir.y * maxi(best_neg - 1, 1))
	var b_off := Vector3(best_dir.x * maxi(best_pos - 1, 1), 1.04, best_dir.y * maxi(best_pos - 1, 1))
	# Shift slightly off the hero so the hero stands right beside the fiery path rather than occluding the bolt.
	var side := Vector3(-best_dir.y, 0.0, best_dir.x).normalized() * 0.65
	return [hpos + a_off + side, hpos + b_off + side]


func _settle(view: World3DView, hero: Hero) -> void:
	view.ground.grass.work(Vector2(hero.cell), 0)
	Quality3D.apply(int(_o.step), root, view.clock, view.grid)
	for _i in READY_FRAMES:
		await process_frame


func _capture(path: String, label: String) -> Dictionary:
	return await _capture_sharp(path, label)


func _capture_sharp(path: String, label: String) -> Dictionary:
	# First measure exact Medium-step draws & triangles, then capture full-resolution sharp PNG (as shot_game.gd --sharp=1).
	var view: World3DView = current_scene.view3d
	Quality3D.apply(int(_o.step), root, view.clock, view.grid)
	for _i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var draws := int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	var tris := int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X
	for _i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	Quality3D.apply(int(_o.step), root, view.clock, view.grid)
	print("SHOT %-28s %s  tris=%d  draws=%d" % [label, path.get_file(), tris, draws])
	return {"tris": tris, "draws": draws}


func _walkable(gen: WorldGenerator, spec: String) -> Vector2i:
	var at := Vector2i(int(spec.get_slice(",", 0)), int(spec.get_slice(",", 1)))
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at
