extends Control
## Studio splash: the Skunk Season Trail & AI Co. logo on white, fading in and out. Tap to
## skip. Developer launches (any command-line options) skip straight into the game.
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


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed):
		_next()


func _next() -> void:
	if _done:
		return
	_done = true
	get_tree().change_scene_to_file("res://scenes/menu.tscn")
