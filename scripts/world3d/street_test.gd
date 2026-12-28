class_name StreetTest
extends Node
## A test the player starts on a phone (menu, "New 3D world"): the busiest places of a town in a world of its own, by day and by night, with
## the hero walking to and fro, and what the phone made of them (PerfProbe). The player's own game is saved before and not touched.
## On a PC: --view3d=1 --streets=8 or --streets=9 (the towns of that layout version), --streets-secs=3 for a quick look at the test itself.

const SECONDS := 10.0  # at each place and hour
const WARM := 2.5  # before the counting starts
const HOURS: Array[float] = [12.0, 22.0]
const STEP := 2  # Medium, whatever the player has chosen: the step the goal is set for (GUIDE.md 8.1)
## The places with the most triangles and draw calls of all that were counted (docs/plans/world_rebuild/handover/2026-12-27/coordinator_thread.md), by layout version.
const PLACES := {
	8: {"seed": 7, "at": {"market square": Vector2i(21, -13), "main street": Vector2i(-14, 16), "timber street": Vector2i(24, 30), "thick grove": Vector2i(-222, 252)}},
	9: {"seed": 9, "at": {"south street": Vector2i(1, 61), "garden street": Vector2i(50, -9), "crossroads": Vector2i(3, -45), "tavern corner": Vector2i(-57, -4)}},
}

static var version := 0  # 0: no test

var main: Node
var _way := Vector2.ZERO


## From the menu of a running game.
static func begin(tree: SceneTree, layout: int) -> void:
	tree.current_scene.call("save_game")
	tree.current_scene.call("_flush_cache")
	version = layout
	var session := tree.root.get_node("Session")
	session.save_path = ""
	session.new_character = {}
	tree.paused = false
	session.call("_enter_game", "")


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
	_way = Vector2.ZERO
	probe.queue_free()
	_show(text)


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
	words.text = "\n\n".join(Array(text).map(func(l: String) -> String: return l.get_slice("  script", 0).trim_prefix("PERF ")))  # (Copy gives all of it)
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
