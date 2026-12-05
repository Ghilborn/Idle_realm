extends Control
## Studio splash: the Skunk Season Trail & AI Co. logo on white, fading in and out. Tap to
## skip. Developer launches (any command-line options) skip straight into the game. The last
## character's world starts loading meanwhile (Session.prefetch).
## The logo picture is assets/ui/skunk_season_logo.png (made by tools/blender/logo_text.py).

const HOLD := 1.8
const FADE := 0.6
const LOGO := "res://assets/ui/skunk_season_logo.png"

var _done := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var args := Array(OS.get_cmdline_user_args())
	if args.any(func(a: String) -> bool: return a.begins_with("--menu")):
		get_tree().change_scene_to_file.call_deferred("res://scenes/menu.tscn")  # dev: --menu=create
		return
	if not args.is_empty():
		get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn")
		return
	var resume := String(get_node("/root/Session").take_resume())
	if resume != "":  # (switched away a few minutes ago: straight back into the game)
		get_node("/root/Session").play.call_deferred(resume)
		return
	var bg := ColorRect.new()
	bg.color = Color.WHITE
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var logo := TextureRect.new()
	logo.texture = load(LOGO) as Texture2D
	logo.set_anchors_preset(Control.PRESET_FULL_RECT)
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.offset_left = 40
	logo.offset_right = -40
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.modulate.a = 0.0
	add_child(logo)
	var tw := create_tween()
	tw.tween_property(logo, "modulate:a", 1.0, FADE)
	tw.tween_interval(HOLD)
	tw.tween_property(logo, "modulate:a", 0.0, FADE)
	tw.tween_callback(_next)
	_prefetch_last.call_deferred()


## The world for "Continue" starts being made behind the logo (on worker threads; the menu
## carries on with it).
func _prefetch_last() -> void:
	await get_tree().process_frame  # (the logo is up first)
	var session := get_node("/root/Session")
	var chars: Array = session.characters()
	if not chars.is_empty():
		session.prefetch(String((chars[0] as Dictionary)["path"]))


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed):
		_next()


func _next() -> void:
	if _done:
		return
	_done = true
	get_tree().change_scene_to_file("res://scenes/menu.tscn")
