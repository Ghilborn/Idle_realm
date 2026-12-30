class_name WatchMode
extends CanvasLayer
## Watch mode (docs/plans/world_rebuild, S5-25): an idle game left open because it is beautiful. After a while without a touch, or from
## its button, the HUD fades to a thin line. The zoom stays as the player left it (the owner, 30 December: no zoom, no camera button); where he has drawn nearer than the
## furthest view there is room to glide a little, the hero at a third of the picture and the light or the work at the other. A tap brings everything back at once. Numbers: data/world3d/watch.json. In a developer's run only with --watch=1 (--watch=5: after 5 seconds).

signal changed(on: bool)

const BOOK := "res://data/world3d/watch.json"
const CHOICES := {"Off": 0, "After 40 seconds": 40, "After 2 minutes": 120, "After 5 minutes": 300}
const DEAF := 300  # milliseconds

static var _book := {}

var hero: Hero
var hud: Hud
var camera: Camera2D
var view: World3DView
var may: Callable  # () -> bool: may it start by itself now?
var on := false
var shift := Vector2.ZERO:  # 2D pixels from him to the middle of the picture
	set(to):
		shift = to
		if view != null:
			view.rig.aside = to
var idle := 0.0  # seconds since the last touch
var scene := "travel"

var _base := 1.0  # the furthest zoom: the land beyond it need not be there
var _next := ""
var _held := 0.0
var _back := 0.0  # 1 .. 0 while the camera comes back
var _from := Vector2.ZERO
var _line: Label
var _bar: ColorRect
var _rate := 0.0
var _deaf := 0  # until when taps are for nobody


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(BOOK))
	return _book


## Is there a watch mode at all? 1 = as the owner sets it, more = after so many seconds, 0 = no.
static func wanted() -> float:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--watch="):
			return float(a.get_slice("=", 1))
	return 1.0 if OS.get_cmdline_user_args().is_empty() else 0.0  # (a developer's run is not disturbed)


## Seconds without a touch until it starts by itself, 0 = only from its button.
static func after() -> float:
	if wanted() > 1.0:
		return wanted()
	return float(Settings.get_value("watch_after") if Settings.is_set("watch_after") else book().after)


## The line of the Menu tab.
static func setting() -> Control:
	var row := HBoxContainer.new()
	var what := Label.new()
	what.text = "Watch mode: the buttons fade away"
	what.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	what.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	what.add_theme_font_size_override("font_size", 18)
	var pick := OptionButton.new()
	pick.custom_minimum_size = Vector2(240, 64)
	pick.add_theme_font_size_override("font_size", 18)
	for c: String in CHOICES:
		pick.add_item(c)
		if is_equal_approx(CHOICES[c], after()):
			pick.select(pick.item_count - 1)
	pick.item_selected.connect(func(i: int) -> void: Settings.set_value("watch_after", CHOICES.values()[i]))
	row.add_child(what)
	row.add_child(pick)
	return row


func setup(the_hero: Hero, the_hud: Hud, the_camera: Camera2D, the_view: World3DView, furthest: float) -> void:
	ActorLayer.names = 1.0
	hero = the_hero
	hud = the_hud
	camera = the_camera
	view = the_view
	_base = furthest
	layer = hud.layer + 1
	_line = Label.new()
	_line.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_line.offset_top = -44.0
	_line.offset_bottom = -12.0
	_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_line.clip_text = true
	_line.add_theme_font_size_override("font_size", 18)
	_line.add_theme_color_override("font_color", Color(0.96, 0.93, 0.85, 0.85))
	_line.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	_line.add_theme_constant_override("outline_size", 4)
	_bar = ColorRect.new()
	_bar.color = Color(0.88, 0.73, 0.31, 0.8)
	_bar.anchor_top = 1.0
	_bar.anchor_bottom = 1.0
	_bar.offset_top = -4.0
	for c: Control in [_line, _bar]:
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE  # (_input asks for them)
		c.modulate.a = 0.0
		add_child(c)
	if hud._zoom_in_btn != null:
		var eye := hud._zoom_in_btn.duplicate(0) as Button
		eye.text = ""
		eye.name = "Watch"
		eye.disabled = false
		eye.draw.connect(func() -> void:
			var m := eye.size / 2.0
			var c := Color(0.96, 0.93, 0.85)
			for s: float in [1.0, -1.0]:
				eye.draw_arc(m + Vector2(0, 10.0 * s), 20.0, -PI / 2.0 * s - 0.95, -PI / 2.0 * s + 0.95, 16, c, 2.5, true)
			eye.draw_circle(m, 5.0, c))
		eye.pressed.connect(start)
		hud._zoom_in_btn.get_parent().add_child(eye)


func _input(event: InputEvent) -> void:
	var touch := (event is InputEventScreenTouch or event is InputEventMouseButton or event is InputEventKey) and event.is_pressed()
	if touch or event is InputEventScreenDrag:
		idle = 0.0
	if Time.get_ticks_msec() < _deaf and event is InputEventFromWindow:  # (a finger comes twice: as a touch and as a mouse)
		get_viewport().set_input_as_handled()
		return
	if not on or not touch:
		return
	get_viewport().set_input_as_handled()  # (the tap must not press a button that nobody sees)
	_deaf = Time.get_ticks_msec() + DEAF
	stop()


func start() -> void:
	if on:
		return
	on = true
	_next = ""
	_held = 0.0
	scene = scene_of(hero)
	Quality3D.most = int(book().fps)
	Engine.max_fps = Quality3D.pace(Quality3D.goal())
	if view != null and view.grid != null:
		_rate = view.grid.rate
		view.grid.rate = minf(_rate, float(book().grid))
	changed.emit(true)


func stop() -> void:
	if not on:
		return
	on = false
	idle = 0.0
	_from = shift
	_back = 1.0
	_show(0.0)
	_names(1.0)
	Quality3D.most = 0
	Engine.max_fps = Quality3D.pace(Quality3D.goal())
	if view != null and view.grid != null and _rate > 0.0:
		view.grid.rate = float(Quality3D.now.get("grid_rate", _rate))
	changed.emit(false)


## How far the HUD is gone: 0 = there, 1 = only the thin line.
func _show(gone: float) -> void:
	var root := hud.get_child(0) as Control
	root.modulate.a = 1.0 - gone
	root.visible = gone < 1.0
	for c: Control in [_line, _bar]:
		c.modulate.a = gone


## The names over the heads go with the HUD.
func _names(there: float) -> void:
	ActorLayer.names = there
	for c: Node in view.world.get_children() if view != null else []:
		if c is Npc or c is Monster:
			(c as CanvasItem).self_modulate.a = there


func step(delta: float) -> void:
	if not on:
		idle += delta
		if _back > 0.0:
			_back = maxf(_back - delta / float(book().back), 0.0)
			shift = _from * smoothstep(0.0, 1.0, _back)
		elif after() > 0.0 and idle >= after() and may.call():
			start()
		return
	if not may.call():
		stop()
		return
	_show(move_toward(_line.modulate.a, 1.0, delta / float(book().fade)))
	_names(1.0 - _line.modulate.a)
	_line.text = hud._activity_label.text
	_bar.size.x = get_viewport().get_visible_rect().size.x * clampf(hero.task_progress(), 0.0, 1.0)
	var now_is := scene_of(hero)
	if now_is == scene:
		_held = 0.0
	else:
		_held = _held + delta if now_is == _next else 0.0
		_next = now_is
		if _held >= float(book().settle):
			scene = now_is
	if in_room():  # (CameraRig3D frames the room as a whole)
		shift = glide(shift, Vector2.ZERO, delta)
		return
	var half := get_viewport().get_visible_rect().size / 2.0
	var z := camera.zoom.x
	var want := place(toward(), half, z, _base)
	shift = glide(shift, want, delta).clamp(-room(half, z, _base), room(half, z, _base))


func in_room() -> bool:
	return view != null and view.rig.room.has_area()


static func scene_of(h: Hero) -> String:
	var foe: Variant = h.plan.get("target")
	if is_instance_valid(foe) and foe is Monster and h.cell.distance_squared_to((foe as Monster).cell) < 36:
		return "fight"
	return {Walker.State.WALKING: "travel", Walker.State.WORKING: "work"}.get(h.state, "rest")


## What the picture looks to besides the hero, in 2D pixels from him: by night the nearest flame, else what he faces.
func toward() -> Vector2:
	if scene == "travel":
		return Vector2.ZERO
	if view != null and (Lighting.night > float(book().dark)):
		var best := float(book().near)
		var found := Vector2.ZERO
		var here := Vector2(hero.cell) + Vector2(0.5, 0.5)
		for l: Node in view.layers:
			if l is LampKeeper:
				for f: LampKeeper.Flame in (l as LampKeeper).flames:
					if f.number >= 0 and f.at.distance_to(here) < best and f.at.distance_to(here) > 0.8:
						best = f.at.distance_to(here)
						found = f.at - here
		if found != Vector2.ZERO:
			return _seen(found)
	return FACES.get(hero.facing_name(), Vector2.ZERO) * 90.0


## So many cells away, on the screen.
static func _seen(way: Vector2) -> Vector2:
	return Vector2(way.x - way.y, (way.x + way.y) * 0.5) * Iso3D.PX * sqrt(0.5)


const FACES := {"n": Vector2(0, -1), "s": Vector2(0, -0.3), "w": Vector2(-1, -0.4), "e": Vector2(1, -0.4), "nw": Vector2(-1, -0.7), "ne": Vector2(1, -0.7), "sw": Vector2(-1, -0.3), "se": Vector2(1, -0.3)}  # (never down: on a phone held upright that is mostly ground)


## Where the middle of the picture goes: so far towards what he looks to that he stands at a third of it. `half`: half the screen in pixels.
static func place(to: Vector2, half: Vector2, z: float, base: float) -> Vector2:
	var third := half * 2.0 * float(book().third) / z
	var way := Vector2(clampf(to.x / 60.0, -1.0, 1.0), clampf(to.y / 60.0, -1.0, float(book().down)))
	return (way * third).clamp(-room(half, z, base), room(half, z, base))


## How far the picture may go from him without showing land beyond the furthest view: only that much is there.
static func room(half: Vector2, z: float, base: float) -> Vector2:
	return (half / base - half / z).max(Vector2.ZERO)


## Softly, and never faster than `move` units a second.
static func glide(from: Vector2, to: Vector2, delta: float) -> Vector2:
	var way := (to - from) * (1.0 - exp(-0.9 * delta))
	return from + way.limit_length(float(book().move) * Iso3D.PX * delta)

