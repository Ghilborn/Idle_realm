class_name World3DLab
extends Node3D
## The lab: one scene to look at everything the world rebuild makes, on the PC and on the phone (docs/plans/world_rebuild).
##   godot --path . res://scenes/world3d_lab.tscn -- [--set=tavern_hearth] [--side=S] [--hour=22] [--open=1] [--voxel=0.0625]
##       [--live=1] [--zoom=1.0] [--at=x,z] [--who=x,z] [--clip=stance] [--shot=<file> --seconds=2]

const SETS := ["tavern_hearth", "toy"]
const SIDES := ["S", "E", "N", "W"]
const VOXELS := [0.0, 0.03, 0.0625, 0.125]
const HOME := Vector2i(100, 100)

var set_id := "tavern_hearth"
var side := "S"
var hour := 22.0
var building: SetNode
var clock := SkyClock.new()
var grid: LightGrid
var rig := CameraRig3D.new()
var target := Node2D.new()  # what the camera follows, in 2D view pixels
var cam := Camera2D.new()
var panel: VBoxContainer
var people: Array[Actor3D] = []
var voxel := 0

var _ground: MeshInstance3D
var _dust: Node3D
var _torch := -1
var _label: Label
var _args := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			_args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	set_id = _args.get("set", set_id)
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
	_stand_people()
	if _args.has("shot"):
		panel.visible = false
		_shoot()


func build() -> void:
	if building != null:
		building.queue_free()
		_ground.queue_free()
	Iso3D.origin = HOME
	building = SetNode.new()
	building.setup(set_id, side, HOME, 7)
	add_child(building)
	building.join(grid)
	var s := building.size
	var street := building.outside() - HOME
	var road := func(x: float, z: float) -> float:
		if side == "S":
			return clampf(1.6 - absf(z - (s.y + 2.4 + 0.4 * sin(x * 0.35))) * 0.62, 0.0, 1.0) if z > s.y else 0.0
		if side == "E":
			return clampf(1.6 - absf(x - (s.x + 2.4 + 0.4 * sin(z * 0.35))) * 0.62, 0.0, 1.0) if x > s.x else 0.0
		return clampf(1.4 - absf(Vector2(x, z).distance_to(Vector2(street) + Vector2(0.5, 0.5))) * 0.5, 0.0, 1.0)
	_ground = GroundPatch.make(Rect2(-22, -22, s.x + 44, s.y + 44), Rect2(0.5, 0.5, s.x - 1.0, s.y - 1.0), road, 5)
	add_child(_ground)


## The camera goes where the pictures of build_set.py look: the room when it is open, the whole house when it is closed.
func look_at_set() -> void:
	var s := building.size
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


func house_at(c: Vector2) -> SetNode:
	return building if Rect2(Vector2(building.cell), Vector2(building.size)).has_point(c + Vector2(0.5, 0.5)) else null


func _process(delta: float) -> void:
	clock.apply(clock.at(hour))
	building.lamps = clock.now.lamps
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
		target.position -= event.relative / cam.zoom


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
	button(row, "Open", func() -> void: building.open("closed" if building.state != "closed" else "in"))
	button(row, "Upstairs", func() -> void: building.open("up_in" if building.state != "up_in" else "in"))
	button(row, "Side", func() -> void: _change(set_id, SIDES[(SIDES.find(side) + 1) % 4]))
	button(row, "Next set", func() -> void: _change(SETS[(SETS.find(set_id) + 1) % SETS.size()], side))
	button(row, "Voxel", func() -> void:
		voxel = (voxel + 1) % VOXELS.size()
		RenderingServer.global_shader_parameter_set("w3_voxel", VOXELS[voxel]))
	for clip: String in ["stance", "walk", "sit"]:
		button(row, clip.capitalize(), func() -> void:
			for a in people:
				a.play(clip))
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
	if SetLibrary.exists(to_set, SetLibrary.plan_of(to_side)):
		set_id = to_set
		side = to_side
		build()
		look_at_set()
