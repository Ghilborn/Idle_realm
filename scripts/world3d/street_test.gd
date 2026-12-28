class_name StreetTest
extends Node
## A test the player starts on a phone (menu, "New 3D world"): the busiest places of a town in a world of its own, by day and by night, with
## the hero walking to and fro, and what the phone made of them (PerfProbe). The player's own game is saved before and not touched.
## On a PC: --view3d=1 --streets=8 or --streets=9 (the towns of that layout version), --streets-secs=3 for a quick look at the test itself.

const SECONDS := 10.0  # at each place and hour
const WARM := 2.5  # before the counting starts
const HOURS: Array[float] = [12.0, 22.0]
const TRY := 1.6  # for each thing that is left out in turn (_costs), and as long again before it to settle
const COSTS_AT := "tavern corner"
const STEP := 2  # Medium, whatever the player has chosen: the step the goal is set for (GUIDE.md 8.1)
## The places with the most triangles and draw calls of all that were counted (docs/plans/world_rebuild/handover/2026-12-27/coordinator_thread.md), by layout version.
const PLACES := {
	8: {"seed": 7, "at": {"market square": Vector2i(21, -13), "main street": Vector2i(-14, 16), "timber street": Vector2i(24, 30), "thick grove": Vector2i(-222, 252)}},
	9: {"seed": 9, "at": {"south street": Vector2i(1, 61), "garden street": Vector2i(50, -9), "crossroads": Vector2i(3, -45), "tavern corner": Vector2i(-57, -4)}},
}

static var version := 0  # 0: no test

static var _held := 0  # MB of textures in the game it was started from

var main: Node
var _way := Vector2.ZERO


## From the menu of a running game.
static func begin(tree: SceneTree, layout: int) -> void:
	tree.current_scene.call("save_game")
	tree.current_scene.call("_flush_cache")
	version = layout
	_held = _textures()
	var session := tree.root.get_node("Session")
	session.save_path = ""
	session.new_character = {}
	tree.paused = false
	session.call("_enter_game", "")


static func _textures() -> int:
	return int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0)


## What main.gd is told in place of its command line ("" = nothing).
static func arg(key: String) -> String:
	if version == 0:
		return ""
	return String({"seed": str(PLACES[version].seed), "layout": str(version), "hour": str(HOURS[0])}.get(key, ""))


static func asked_for() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--streets="):
			version = int(a.get_slice("=", 1))


func _init(the_game: Node) -> void:
	main = the_game
	name = "StreetTest"
	process_priority = 1000  # (after the game has set what the joystick says)


func _ready() -> void:
	_run.call_deferred()


func _process(_delta: float) -> void:
	main.hero.dev_input = _way


func _run() -> void:
	var seconds := SECONDS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--streets-secs="):
			seconds = float(a.get_slice("=", 1))
	var hero: Hero = main.hero
	main.hud.visible = false
	hero.set_dev_mode(true)
	get_tree().call_group("quality_3d_actors", "apply_quality_tier", STEP)
	var probe := PerfProbe.new()
	add_child(probe)
	var text := PackedStringArray(["%s, Android %s, %s" % [OS.get_model_name(), OS.get_version(), RenderingServer.get_video_adapter_name()],
		"chosen: %s, blocks %d, picture %s, textures %d MB before the test and %d MB at its start" % [Settings.get_value("graphics_quality"), int(Settings.get_value("block_size")), get_window().size, _held, _textures()],
		"%s towns, quality %s, screen %.0f Hz" % ["new" if version >= 9 else "today's", Quality3D.now.get("name", "?"), DisplayServer.screen_get_refresh_rate()]])
	for place: String in PLACES[version].at:
		probe.place = place
		hero.teleport(_free(PLACES[version].at[place]))
		for hour in HOURS:
			hero.life.day_offset = World3DView.share_of(hour) * float(Life.data()["day_seconds"]) - hero.clock
			_way = Vector2.ZERO
			while not main.world.finish_view(main.world.view_chunks(main._view_rect()), 12000):
				await get_tree().process_frame
			Quality3D.apply(STEP, get_viewport(), null, null)  # (sharp again: Quality3D.watch may have made the picture coarser)
			await _walk(WARM)
			probe.rows.clear()
			await _walk(seconds)
			text.append(PerfProbe.summary("%s %d h" % [place, int(hour)], probe.take()) + "  " + String(Quality3D.now.get("name", "")))
			if place == COSTS_AT and hour == HOURS[0]:
				_way = Vector2.ZERO
				text.append_array(await _costs())
				probe.rows.clear()
	_way = Vector2.ZERO
	probe.queue_free()
	_show(text)


## What each part of the picture costs the graphics chip, and what the calculating goes into: one thing after the other is left out while the
## hero stands still. Without the brake on the pictures a second, or the chip takes its time.
func _costs() -> PackedStringArray:
	var out := PackedStringArray()
	var view: World3DView = main.view3d
	var w := get_viewport()
	var now := Quality3D.now
	var hide := func(names: Array, on: bool) -> void:
		for l: Node3D in view.layers:
			if String(l.name) in names:
				l.visible = on
	var front: SubViewport = view.front._port
	RenderingServer.viewport_set_measure_render_time(front.get_viewport_rid(), true)
	var tries := {
		"all": [func() -> void: pass, func() -> void: pass],
		"no edge smoothing": [func() -> void: w.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED, func() -> void: w.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA],
		"no msaa": [func() -> void: w.msaa_3d = Viewport.MSAA_DISABLED, func() -> void: w.msaa_3d = int(now.msaa) as Viewport.MSAA],
		"no sun shadow": [func() -> void: view.clock.sun.shadow_enabled = false, func() -> void: view.clock.sun.shadow_enabled = true],
		"no glow": [func() -> void: view.clock.environment.glow_enabled = false, func() -> void: view.clock.environment.glow_enabled = true],
		"scale 0.65": [func() -> void: w.scaling_3d_scale = 0.65, func() -> void: w.scaling_3d_scale = float(now.scale)],
		"scale 0.4": [func() -> void: w.scaling_3d_scale = 0.4, func() -> void: w.scaling_3d_scale = float(now.scale)],
		"nothing before him": [func() -> void: front.render_target_update_mode = SubViewport.UPDATE_DISABLED, func() -> void: pass],
	}
	for l: Node3D in view.layers:
		if l.visible:
			tries["no " + String(l.name)] = [hide.bind([String(l.name)], false), hide.bind([String(l.name)], true)]
	tries["blocks"] = [Quality3D.set_blocks.bind(2), Quality3D.set_blocks.bind(int(Settings.get_value("block_size")))]
	tries["all again"] = tries["all"]
	Engine.max_fps = 0
	for what: String in tries:
		tries[what][0].call()
		await get_tree().create_timer(TRY, true, false, true).timeout
		var gpu := PackedFloat32Array()
		var frames := 0
		var from := Time.get_ticks_msec()
		while Time.get_ticks_msec() - from < TRY * 1000.0:
			await get_tree().process_frame
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(w.get_viewport_rid()) + (RenderingServer.viewport_get_measured_render_time_gpu(front.get_viewport_rid()) if front.render_target_update_mode != SubViewport.UPDATE_DISABLED else 0.0))
			frames += 1
		tries[what][1].call()
		gpu.sort()
		out.append("COST %-22s graphics %6.2f ms  %5.1f fps  calls %d" % [what, gpu[gpu.size() / 2], frames * 1000.0 / (Time.get_ticks_msec() - from),
			int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))])
	Engine.max_fps = Quality3D.pace(int(now.fps))
	Prof.on = true
	Prof.take()
	var pictures := Engine.get_process_frames()
	await get_tree().create_timer(3.0, true, false, true).timeout
	var spans := Prof.take()
	Prof.on = false
	pictures = Engine.get_process_frames() - pictures
	var names := spans.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return spans[a] > spans[b])
	for n: String in names.slice(0, 14):
		out.append("TIME %-30s %6.2f ms" % [n, spans[n] / pictures])
	return out


## To and fro, along the street as the camera sees it.
func _walk(seconds: float) -> void:
	var from := Time.get_ticks_msec()
	while Time.get_ticks_msec() - from < seconds * 1000.0:
		_way = Vector2(1.0, 0.5) if int((Time.get_ticks_msec() - from) / 2500.0) % 2 == 0 else Vector2(-1.0, -0.5)
		await get_tree().process_frame


func _free(at: Vector2i) -> Vector2i:
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and main.generator.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at


func _show(text: PackedStringArray) -> void:
	var full := "\n".join(text)
	print(full)
	if OS.has_feature("editor") and "--streets-quit" in OS.get_cmdline_user_args():
		get_tree().quit()
		return
	var over := CanvasLayer.new()
	over.layer = 95
	add_child(over)
	var back := PanelContainer.new()
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 24)
	over.add_child(back)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 18)
	back.add_child(box)
	var words := Label.new()
	words.text = "\n\n".join(Array(text).filter(func(l: String) -> bool: return not (l.begins_with("COST") or l.begins_with("TIME"))).map(func(l: String) -> String: return l.get_slice("  script", 0).trim_prefix("PERF ")))  # (Copy gives all of it)
	words.add_theme_font_size_override("font_size", 20)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(words)
	var copy := _button(box, "Copy the figures")
	copy.pressed.connect(func() -> void:
		DisplayServer.clipboard_set(full)
		copy.text = "Copied")
	_button(box, "Back to the menu").pressed.connect(func() -> void:
		version = 0
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
		get_tree().root.get_node("Session").call("back_to_menu"))


static func _button(box: Control, text: String) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 84)
	b.add_theme_font_size_override("font_size", 24)
	box.add_child(b)
	return b
