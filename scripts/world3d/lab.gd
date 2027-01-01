class_name World3DLab
extends Node3D
## The lab: one scene to look at everything the world rebuild makes, on the PC and on the phone (docs/plans/world_rebuild).
##   godot --path . res://scenes/world3d_lab.tscn -- [--set=tavern_hearth | --set=kit:blacksmith [--style=timber --size=7x6 --stories=2]] [--side=S] [--hour=22] [--open=1] [--voxel=0.0625]
##       [--who=x,z] = three looks side by side instead of the hero, the guests and the barmaid; [--people=0] nobody
##       [--show=<file prefix>] the 25-second show with pictures at seconds 3, 8, 14 and 23; [--quality=5]
##       [--both=1] both taverns on one street; [--swaps=1] tries the A | B button
##       [--perf=60 --step=5] measures a fixed walk for that many seconds on one quality step, or on all six
##       [--live=1] [--zoom=1.0] [--at=x,z] [--who=x,z] [--clip=stance] [--dress=rich] [--skin=adobe] [--seed=7] [--shot=<file> --seconds=2]

const SETS := ["tavern_hearth", "tavern_kit", "toy"]
const SIDES := ["S", "E", "N", "W"]
const VOXELS := [0.0, 0.03, 0.0625, 0.125]
const HOME := Vector2i(100, 100)

var set_id := "tavern_hearth"
var side := "S"
var hour := 22.0
var building: Node3D  # SetNode or KitHouse
var clock := SkyClock.new()
var grid: LightGrid
var rig := CameraRig3D.new()
var target := Node2D.new()  # what the camera follows, in 2D view pixels
var cam := Camera2D.new()
var panel: VBoxContainer
var people: Array[Actor3D] = []
var beside: Node3D  # the other tavern, when both stand on the street
var walk: LabWalk
var follow := false  # the camera goes with the hero
var voxel := 0

var _ground: MeshInstance3D
var _dust: Node3D
var _dragged := 0.0
var _label: Label
var _args := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			_args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	set_id = _args.get("set", set_id)
	if _args.has("layout"):  # (9: the rooms of new worlds)
		BuildingShape.set_layout_version(int(_args.layout))
	side = _args.get("side", side)
	hour = float(_args.get("hour", "22"))
	voxel = maxi(0, VOXELS.find(float(_args.get("voxel", "0"))))
	add_child(rig)
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	add_child(we)
	var sun := SkyClock.make_sun()
	add_child(sun)
	clock.sun = sun
	clock.environment = we.environment
	clock.live_sun = _args.get("live", "1") == "1"
	grid = LightGrid.new()
	add_child(grid)
	add_child(target)
	target.add_child(cam)
	cam.position_smoothing_enabled = not _args.has("shot")
	cam.position_smoothing_speed = 6.0
	cam.zoom = Vector2.ONE * ArtScale.zoom(0.7143) * float(_args.get("zoom", "1"))
	var over := CanvasLayer.new()
	add_child(over)
	over.add_child(SkyClock.edge())
	_buttons(over)
	RenderingServer.global_shader_parameter_set("w3_voxel", VOXELS[voxel])
	build()
	if _args.get("open", "0") != "0":
		building.open("up_in" if _args.open == "up" else "in")
		building.step(3.0)
	look_at_set()
	if _args.has("both"):
		both()
		beside.open(building.state)
		beside.step(3.0)
	if _args.has("quality"):
		Quality3D.apply(int(_args.quality), get_viewport(), clock, grid)
	if _args.has("who"):
		_stand_people()
	elif _args.has("perf") and not _args.has("speed") and not _args.has("findout"):
		_measure()
	elif _args.has("show"):
		_film()
	elif _args.has("swaps"):
		_swap_test()
	else:
		follow = not _args.has("shot")
	if _args.has("steps"):
		_all_steps.call_deferred()
	if _args.has("cause"):
		_find_cause.call_deferred()
	if _args.has("findout"):
		_find_out.call_deferred()
	if _args.has("speed"):
		_speed_test.call_deferred(false)
	if _args.has("shot"):
		panel.visible = false
		_shoot()


func build() -> void:
	if building != null:
		building.queue_free()
		_ground.queue_free()
		if beside != null:
			both()
	Iso3D.origin = HOME
	var dice := int(_args.get("seed", "7"))
	building = KitHouse.new() if _of_kit(set_id) else SetNode.new()
	building.clock = clock
	if _of_kit(set_id):
		building.setup(_kit_house(HOME, dice))
	else:
		building.setup(set_id, side, HOME, dice)
	if _args.has("dress"):
		building.dress(_args.dress)
	if _args.has("skin") and building is SetNode:
		building.wear(_args.skin)
	add_child(building)
	building.join(grid)
	_people()
	var s: Vector2i = building.size
	var street: Vector2i = building.outside() - HOME
	var road := func(x: float, z: float) -> float:
		if side == "S":
			return clampf(1.6 - absf(z - (s.y + 2.4 + 0.4 * sin(x * 0.35))) * 0.62, 0.0, 1.0) if z > s.y else 0.0
		if side == "E":
			return clampf(1.6 - absf(x - (s.x + 2.4 + 0.4 * sin(z * 0.35))) * 0.62, 0.0, 1.0) if x > s.x else 0.0
		return clampf(1.4 - absf(Vector2(x, z).distance_to(Vector2(street) + Vector2(0.5, 0.5))) * 0.5, 0.0, 1.0)
	var notched := str(SetLibrary.info(set_id).get("solid", [])).contains(" #") or str(SetLibrary.info(set_id).get("solid", [])).contains("# ")
	_ground = GroundPatch.make(Rect2(-22, -22, s.x + 44, s.y + 44), Rect2() if notched else Rect2(0.5, 0.5, s.x - 1.0, s.y - 1.0), road, 5)
	add_child(_ground)


## Is it put together from the kit? "tavern_kit" or "kit:<type>".
static func _of_kit(id: String) -> bool:
	return id == "tavern_kit" or id.begins_with("kit:")


## A building of the generator for KitHouse: the tavern as big as the finished one, any other type as --size says.
func _kit_house(at: Vector2i, dice: int) -> Dictionary:
	if set_id.begins_with("kit:"):
		var big: PackedStringArray = _args.get("size", "7x6").split("x")
		return KitHouse.sample(set_id.trim_prefix("kit:"), side, at, dice, _args.get("style", "timber"), Vector2i(int(big[0]), int(big[1])), int(_args.get("stories", "1")))
	return KitHouse.sample("tavern", "S", at, dice, "timber", Vector2i(18, 12))


## The camera goes where the pictures of build_set.py look: the room when it is open, the whole house when it is closed.
func look_at_set() -> void:
	var s: Vector2i = building.size
	var p := Vector2(s.x, s.y) * 0.5
	if building.state != "closed":
		p = Vector2(s.x * 0.39, s.y * 0.52) if not building.swap else Vector2(s.x * 0.52, s.y * 0.39)
	if _args.has("at"):
		var q: PackedStringArray = _args.at.split(",")
		p = Vector2(float(q[0]), float(q[1]))
	target.position = to_px(p)


## A place on the ground in units from the building's corner -> 2D view pixels.
static func to_px(p: Vector2) -> Vector2:
	var c := p + Vector2(HOME) - Vector2(0.5, 0.5)
	return Vector2((c.x - c.y) * 32.0, (c.x + c.y) * 16.0)


## Three of the hero's looks beside each other: common clothes, plate, a woman's dress. Facing the camera.
func _stand_people() -> void:
	var q: PackedStringArray = _args.get("who", "").split(",", false)
	var from := Vector2(float(q[0]), float(q[1])) if q.size() == 2 else Vector2(building.outside() - HOME)
	for look: Array in [[false, "common", {}], [false, "plate", {"weapon": "sword:iron_ore"}], [true, "nomad", {}]]:
		var a := Actor3D.new()
		add_child(a)
		a.clock = clock
		a.dress(look[0], HeroLook.dress(look[2], look[1], look[0]))
		a.cell_pos = Vector2(HOME) + from + Vector2(1.0, -1.0) * (0.9 * (people.size() - 1.0))
		a.play(_args.get("clip", "stance"))
		people.append(a)


## The hero, guests and barmaid of the house that stands now.
func _people() -> void:
	if walk != null:
		walk.queue_free()
		walk = null
	if _args.has("who") or _args.get("people", "1") == "0":
		return
	walk = LabWalk.new()
	add_child(walk)
	walk.setup(building, clock)
	if _args.has("shot") and _args.get("open", "0") != "0":
		walk.place_hero(building.inside())


func hero_px() -> Vector2:
	var a: Actor3D = walk.hero.body
	return to_px(a.cell_pos - Vector2(HOME) + Vector2(0.5, 0.5)) - Vector2(0.0, a.height * Iso3D.PX_UP)


## The show as pictures: time runs in fixed steps, however slow the machine is.
func _film() -> void:
	panel.visible = false
	set_process(false)
	building.by_itself = false
	follow = true
	cam.position_smoothing_enabled = false
	walk.start_show()
	var t := 0.0
	var left: Array = [3.0, 8.0, 14.0, 23.0]
	while walk.showing >= 0.0:
		const STEP := 0.1
		t += STEP
		_process(STEP)
		building.step(STEP)
		if not left.is_empty() and t >= left[0] - 0.001:
			await get_tree().process_frame
			_process(0.0)
			await RenderingServer.frame_post_draw
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s_%02d.png" % [_args.show, int(left.pop_front())])
	print("SHOW OK, hero at ", walk.hero.body.cell_pos, " ", walk.hero.body.body._current_kind)
	get_tree().quit()


## Twice from the street through the door to the bar and back, at 12 and at 22 o'clock, on each quality step.
func _measure() -> void:
	panel.visible = false
	var steps: Array = range(Quality3D.steps().size()) if not _args.has("step") else [int(_args.step)]
	for line: String in await _measured(steps, float(_args.perf)):
		print(line)
	get_tree().quit()


func _measured(steps: Array, seconds: float) -> Array[String]:
	var out: Array[String] = []
	follow = true
	var probe := PerfProbe.new()
	add_child(probe)
	if building.state == "closed":
		building.open("in")
	var street: Vector2i = building.outside() + (building.outside() - building.door()) * 6
	for s: int in steps:
		var about := Quality3D.apply(s, get_viewport(), clock, grid)
		var way := walk.way_to(street, building.inside())
		var bar := walk.way_to(building.inside(), walk.beside_tag("bar_counter"))
		way.append_array(bar)
		probe.place = "%s %s" % [set_id, side]
		for h: float in [12.0, 22.0]:
			hour = h
			walk.place_hero(street)
			var ready_at := Time.get_ticks_msec() + 1500
			while Time.get_ticks_msec() < ready_at:
				await get_tree().process_frame  # (loading, the first drawing and the chip's change of speed do not count)
			probe.rows.clear()
			var t := 0.0
			var each := seconds / 2.0
			var from := Time.get_ticks_usec()
			while t < each:
				t = (Time.get_ticks_usec() - from) / 1000000.0
				walk.walk_along(way, pingpong(t / each * 2.0, 1.0))
				await get_tree().process_frame
			out.append(PerfProbe.summary("%s %dh" % [about.name, int(h)], probe.take()))
	probe.queue_free()
	await get_tree().process_frame  # (it stops the clock of the graphics chip when it goes)
	return out


## `--steps=/tmp/name`: a picture of every quality step, changed while it runs.
func _all_steps() -> void:
	panel.visible = false
	for s: int in Quality3D.steps().size():
		Quality3D.apply(s, get_viewport(), clock, grid)
		for i in 12:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [_args.steps, s])
	get_tree().quit()


## The buttons on the phone: both taverns on all steps (about three minutes), or ten minutes on the highest step for the heat. The
## result stays on the screen; Copy puts it on the clipboard.
func _speed_test(heat: bool) -> void:
	panel.visible = false
	var text := PackedStringArray(["%s, %s, %s" % [OS.get_model_name(), RenderingServer.get_video_adapter_name(), get_viewport().get_visible_rect().size * get_viewport().get_screen_transform().get_scale()]])
	var top := Quality3D.steps().size() - 1
	text.append(_making())
	for which: String in (["tavern_hearth", "tavern_kit"] if not heat else [set_id]):
		if set_id != which:
			swap_ab()
		text.append("A finished" if which == "tavern_hearth" else "B kit")
		if heat:
			for minute in 10:
				var one := await _measured([top], 60.0)
				if minute in [0, 4, 9]:
					text.append("minute %d: %s" % [minute + 1, one[1]])
		else:
			text.append_array(await _measured(range(top + 1), float(_args.get("perf", "12"))))
	_show_result(text)


## How long houses from the kit take to make here (S2-27; aim: 60 ms on the other thread, 2 ms on the main one).
func _making() -> String:
	KitHouse.warm()
	var most := [0.0, 0.0, 0.0]
	for i in 6:
		var k := KitHouse.new()
		k.by_itself = false
		k.setup(KitHouse.sample(["house", "blacksmith", "general_store"][i % 3], ["S", "E"][i % 2], HOME + Vector2i(500, 0), 9000 + i, ["timber", "fieldstone"][i % 2]))
		add_child(k)
		most[0] = maxf(most[0], k.make_ms)
		if i > 0:  # (the first one also loads materials)
			most[2] = maxf(most[2], k.main_ms)
		k.open("in")
		most[1] = maxf(most[1], k.make_ms)
		k.queue_free()
	return "kit house, the slowest of 6: outside %.0f ms, rooms %.0f ms, main thread %.1f ms" % most


func _show_result(text: PackedStringArray) -> void:
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	box.grow_vertical = Control.GROW_DIRECTION_BOTH
	var back := PanelContainer.new()
	var words := Label.new()
	var full := "\n".join(text)
	words.text = "\n".join(Array(text).map(func(l: String) -> String: return l.get_slice("  script", 0).trim_prefix("PERF ")))  # (Copy gives all of it)
	words.add_theme_font_size_override("font_size", 17)
	words.custom_minimum_size = Vector2(680, 0)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	back.add_child(words)
	box.add_child(back)
	panel.get_parent().add_child(box)
	button(box, "Copy", func() -> void: DisplayServer.clipboard_set(full))
	button(box, "Close", func() -> void:
		box.queue_free()
		panel.visible = true)
	print(full)
	if _args.has("speed") or _args.has("cause") or _args.has("findout"):
		await get_tree().create_timer(1.0).timeout
		get_viewport().get_texture().get_image().save_png("user://speed.png")
		get_tree().quit()


## What each part of the picture costs: Ultra, then one thing less at a time, and Ultra once more at the end (is it still as fast?).
func _find_cause() -> void:
	panel.visible = false
	follow = true
	hour = 22.0
	building.open("in")
	var text := PackedStringArray(["%s, %s, %s" % [OS.get_model_name(), RenderingServer.get_video_adapter_name(), set_id],
		"screen %.0f Hz" % DisplayServer.screen_get_refresh_rate()])
	var way := walk.way_to(building.outside() + (building.outside() - building.door()) * 6, building.inside())
	way.append_array(walk.way_to(building.inside(), walk.beside_tag("bar_counter")))
	var probe := PerfProbe.new()
	probe.place = set_id
	add_child(probe)
	for what: String in ["warm up", "Ultra", "3D 75%", "no MSAA", "small grid", "no glow", "no sun", "no people", "Ultra again"]:
		_less(what)
		for part in 2:  # the first two seconds do not count
			var from := Time.get_ticks_msec()
			var each := 2000.0 if part == 0 else 10000.0
			probe.rows.clear()
			while Time.get_ticks_msec() - from < each:
				walk.walk_along(way, pingpong((Time.get_ticks_msec() - from) / each * 2.0, 1.0))
				await get_tree().process_frame
		if what != "warm up":
			text.append(PerfProbe.summary(what, probe.take()))
	_less("")
	probe.queue_free()
	_show_result(text)


## Ultra with one thing changed ("" or a name that is not here: Ultra as it is).
func _less(what: String) -> void:
	var root := get_viewport()
	Quality3D.apply(Quality3D.steps().size() - 1, root, clock, grid)
	root.anisotropic_filtering_level = ProjectSettings.get_setting("rendering/textures/default_filters/anisotropic_filtering_level", Viewport.ANISOTROPY_4X)
	var env := _environment()
	if env != null:
		env.glow_enabled = what != "no glow"
	var alone := what == "no people"
	walk.alone = alone
	for g: Variant in walk.guests:
		g.body.process_mode = Node.PROCESS_MODE_DISABLED if alone else Node.PROCESS_MODE_INHERIT
	match what:
		"3D 75%":
			root.scaling_3d_scale = 0.75
		"no MSAA":
			root.msaa_3d = Viewport.MSAA_DISABLED
		"MSAA 2x":
			root.msaa_3d = Viewport.MSAA_2X
		"small grid":
			grid.rate = 20.0
			grid.resize(96)
		"no sun":
			clock.live_sun = false
			if clock.sun != null:
				clock.sun.shadow_enabled = false
		"shadow 2048":
			RenderingServer.directional_shadow_atlas_set_size(2048, true)
		"aniso 2x":
			root.anisotropic_filtering_level = Viewport.ANISOTROPY_2X
		"two brakes":  # as it was until 2026-12-25
			Engine.max_fps = int(Quality3D.now.fps)
		"no brake":
			Engine.max_fps = 0
		"lighter":
			root.msaa_3d = Viewport.MSAA_2X
			RenderingServer.directional_shadow_atlas_set_size(2048, true)
			grid.rate = 30.0
			grid.resize(128)


## The one button for the phone, under four minutes: why frames come late (the brakes against each other, twice, so that heat cannot
## tell for one of them), what each part costs, and a minute on Ultra at the end with a line every 20 seconds, when the phone is warm.
func _find_out() -> void:
	panel.visible = false
	follow = true
	hour = 12.0
	if set_id != "tavern_hearth":
		swap_ab()
	building.open("in")
	var text := PackedStringArray(["%s, Android %s, %s, %s" % [OS.get_model_name(), OS.get_version(), RenderingServer.get_video_adapter_name(),
			get_viewport().get_visible_rect().size * get_viewport().get_screen_transform().get_scale()],
		"screen %.2f Hz, frame pacing %s, mode %s" % [DisplayServer.screen_get_refresh_rate(), ProjectSettings.get_setting("display/window/frame_pacing/android/enable_frame_pacing", "?"),
			ProjectSettings.get_setting("display/window/frame_pacing/android/swappy_mode", "?")]])
	var probe := PerfProbe.new()
	probe.place = set_id
	add_child(probe)
	var quick := float(_args.get("perf", "1"))  # (--perf=0.1: a tenth of the time, to try the test itself)
	await _walk_for(probe, 8.0 * quick)
	text.append("-- why late")
	for what: String in ["two brakes", "one brake", "two brakes", "one brake", "no brake", "lighter"]:
		_less(what)
		await _walk_for(probe, 2.5 * quick)
		text.append(PerfProbe.summary(what, await _walk_for(probe, 10.0 * quick)))
	text.append("-- what it costs (drawn at 140%, so that the chip runs at full speed)")
	for what: String in ["all", "no MSAA", "MSAA 2x", "no sun", "shadow 2048", "small grid", "no glow", "aniso 2x", "no people", "3D 75%", "all"]:
		_less(what)
		get_viewport().scaling_3d_scale *= 1.4
		await _walk_for(probe, 2.5 * quick)
		text.append(PerfProbe.summary(what, await _walk_for(probe, 4.0 * quick)))
	text.append("-- heat")
	_less("")
	for i in 3:
		text.append(PerfProbe.summary("%d s%s" % [20 * (i + 1), _clock_speed()], await _walk_for(probe, 20.0 * quick)))
	probe.queue_free()
	_show_result(text)


## How fast the quickest core of the processor runs now, where the phone tells.
func _clock_speed() -> String:
	for core: int in [8, 7, 3]:
		var f := FileAccess.open("/sys/devices/system/cpu/cpu%d/cpufreq/scaling_cur_freq" % core, FileAccess.READ)
		if f != null:
			return " (%s MHz)" % (f.get_line().to_int() / 1000)
	return ""


## The hero walks in from the street to the bar and back again; what `probe` saw of it.
func _walk_for(probe: PerfProbe, seconds: float) -> Dictionary:
	var way := walk.way_to(building.outside() + (building.outside() - building.door()) * 6, building.inside())
	way.append_array(walk.way_to(building.inside(), walk.beside_tag("bar_counter")))
	probe.rows.clear()
	var from := Time.get_ticks_msec()
	while Time.get_ticks_msec() - from < seconds * 1000.0:
		walk.walk_along(way, pingpong((Time.get_ticks_msec() - from) / 6000.0, 1.0))
		await get_tree().process_frame
	return probe.take()


func _environment() -> Environment:
	for w: Node in find_children("*", "WorldEnvironment", true, false):
		return (w as WorldEnvironment).environment
	return get_viewport().get_camera_3d().environment if get_viewport().get_camera_3d() != null else null


## The finished tavern (A) and the kit tavern (B) change places; hour, hero and camera stay.
func swap_ab() -> void:
	var at: Vector2 = walk.hero.body.cell_pos if walk != null else Vector2.INF
	var was: String = building.state
	set_id = "tavern_kit" if set_id != "tavern_kit" else "tavern_hearth"
	side = "S"
	var look := building.dressing as String
	build()
	building.dress(look)
	if walk != null:
		walk.place_hero(Vector2i(at.round()))
	building.open(was)
	building.step(3.0)


## The other tavern next to this one, as on a street, or away again.
func both() -> void:
	if beside != null:
		beside.queue_free()
		beside = null
		return
	var at := HOME + Vector2i(building.size.x + 4, 0)
	var dice := int(_args.get("seed", "7"))
	if set_id == "tavern_kit":
		beside = SetNode.new()
		beside.clock = clock
		beside.setup("tavern_hearth", "S", at, dice)
	else:
		beside = KitHouse.new()
		beside.clock = clock
		beside.setup(KitHouse.sample("tavern", "S", at, dice, "timber", Vector2i(18, 12)))
	add_child(beside)
	beside.join(grid)


## `--swaps`: the button ten times each way; nodes and memory must be the same after.
func _swap_test() -> void:
	var seen: Array[int] = []
	for i in 22:
		swap_ab()
		for k in 3:
			await get_tree().process_frame
		seen.append(int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
	print("SWAPS ", "OK" if seen[1] == seen[21] and seen[2] == seen[20] else "LEAK", " nodes ", seen)
	get_tree().quit()


func _exit_tree() -> void:
	SetLibrary.finish_loads()
	World3DView.finish_shaders()


func house_at(c: Vector2) -> Node3D:
	return building if Rect2(Vector2(building.cell), Vector2(building.size)).has_point(c + Vector2(0.5, 0.5)) else null


func _process(delta: float) -> void:
	clock.apply(clock.at(hour))
	building.lamps = clock.now.lamps
	if beside != null:
		beside.lamps = clock.now.lamps
		if beside.state != building.state:
			beside.open(building.state)
	if walk != null:
		var h := walk.show_hour()
		if h >= 0.0:
			hour = fposmod(h, 24.0)
		walk.step(delta)
		if follow:
			target.position = hero_px()
	for a in people:
		a.house = house_at(a.cell_pos)
		a.height = 0.0 if a.house != null else -0.1  # (the ground of GroundPatch)
		a.step(delta)
	rig.follow(cam)
	var mid := Iso3D.from_px(target.position, Vector2.ZERO)
	grid.step(delta, Vector2(mid.x, mid.z))
	if _label != null:
		_label.text = "%s %s   %02d:%02d   %d fps   %d calls" % [set_id, side, int(hour), int(fposmod(hour, 1.0) * 60.0), Engine.get_frames_per_second(),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenDrag or (event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT):
		follow = false
		target.position -= event.relative / cam.zoom
		_dragged += event.relative.length()
	elif (event is InputEventScreenTouch or event is InputEventMouseButton) and event.is_pressed():
		_dragged = 0.0
	elif walk != null and _dragged < 12.0 and (event is InputEventScreenTouch or (event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT)):
		follow = true
		walk.tap(get_viewport().get_canvas_transform().affine_inverse() * event.position)


func _shoot() -> void:
	var until := Time.get_ticks_msec() + int(float(_args.get("seconds", "2")) * 1000.0)
	var frames := 0
	while Time.get_ticks_msec() < until or frames < 20:
		await get_tree().process_frame
		frames += 1
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_args.shot)
	print("SHOT ", _args.shot, " calls ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		" triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " texture MB ",
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576)
	get_tree().quit()


func _buttons(over: CanvasLayer) -> void:
	panel = VBoxContainer.new()
	panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	panel.offset_left = 16
	panel.offset_right = -16
	panel.offset_bottom = -24
	panel.add_theme_constant_override("separation", 10)
	over.add_child(panel)
	_label = Label.new()
	_label.add_theme_font_size_override("font_size", 22)
	panel.add_child(_label)
	var s := HSlider.new()
	s.max_value = 24.0
	s.step = 0.05
	s.value = hour
	s.custom_minimum_size = Vector2(0, 64)
	s.value_changed.connect(func(v: float) -> void: hour = v)
	panel.add_child(s)
	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 10)
	row.add_theme_constant_override("v_separation", 10)
	panel.add_child(row)
	button(row, "A | B", swap_ab).custom_minimum_size = Vector2(220, 96)
	button(row, "Both", both)
	button(row, "Open", func() -> void: building.open("closed" if building.state != "closed" else "in"))
	button(row, "Find out (4 min)", _find_out).custom_minimum_size = Vector2(300, 96)
	button(row, "Speed test", _speed_test.bind(false))
	button(row, "What costs", _find_cause)
	button(row, "10 minutes", _speed_test.bind(true))
	button(row, "Upstairs", func() -> void: if building.floors().size() > 1: building.open("up_in" if building.state != "up_in" else "in"))
	button(row, "Side", func() -> void: _change(set_id, SIDES[(SIDES.find(side) + 1) % 4]))
	button(row, "Next set", func() -> void: _change(SETS[(SETS.find(set_id) + 1) % SETS.size()], side))
	button(row, "Dressing", func() -> void:
		var all: Array = ["poor", "common", "rich"] if _of_kit(set_id) else SetLibrary.info(set_id).get("dress", [])
		if not all.is_empty():
			building.dress(all[(all.find(building.dressing) + 1) % all.size()]))
	button(row, "Voxel", func() -> void:
		voxel = (voxel + 1) % VOXELS.size()
		RenderingServer.global_shader_parameter_set("w3_voxel", VOXELS[voxel]))
	for clip: String in ["stance", "walk", "sit"]:
		button(row, clip.capitalize(), func() -> void:
			for a in people:
				a.play(clip)
			if walk != null:
				walk.hero.body.play(clip))
	button(row, "Show", func() -> void:
		follow = true
		walk.start_show())
	button(row, "Quality", func() -> void: Quality3D.apply((Quality3D.step + 1) % Quality3D.steps().size(), get_viewport(), clock, grid))
	button(row, "Numbers", func() -> void:
		var old := get_node_or_null("Probe")
		if old != null:
			old.queue_free()
		else:
			var probe := PerfProbe.new()
			probe.name = "Probe"
			add_child(probe))
	button(row, "Live sun", func() -> void: clock.live_sun = not clock.live_sun)


func button(row: Control, text: String, act: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(150, 72)
	b.add_theme_font_size_override("font_size", 22)
	b.pressed.connect(act)
	row.add_child(b)
	return b


func _change(to_set: String, to_side: String) -> void:
	if _of_kit(to_set) or SetLibrary.exists(to_set, SetLibrary.plan_of(to_side)):
		set_id = to_set
		side = to_side
		build()
		look_at_set()
