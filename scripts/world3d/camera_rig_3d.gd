class_name CameraRig3D
extends Node3D
## The 3D camera that sees exactly what the game's Camera2D sees (GUIDE.md 3.2). follow() every frame, after the hero and the 2D camera
## have moved. In a house it leads the 2D camera a little (frame): nearer, so that the whole room is seen, and towards the room's middle.
## What the player chooses with the buttons or two fingers wins at once and stays until the hero leaves the house.

const EASE_S := 0.8
const LEAN := 0.333  # of the way from the hero to the middle of the room
const NEAREST := 1.6  # as the zoom in the corner of the screen counts: 1 = two screen pixels to one of the 2D world
const FURTHEST := 1.0
const RIM := Vector2(48.0, 130.0)  # 2D pixels round the floor of a room: its walls stand over it

var camera := Camera3D.new()
var aside := Vector2.ZERO  # 2D pixels the picture looks past him (WatchMode)
var room := Rect2i()  # the house the hero is in, in cells of the ground; none = outdoors

var _in := 0.0  # 0 outdoors, 1 in the room
var _last := Rect2i()
var _players := 0.0  # the zoom outdoors
var _own := false  # the player has chosen a zoom in this house
var _zoom := 0.0  # what was set here last
var _offset := Vector2.INF
var _down := 0.0  # screen pixels the hero stands above the middle, as main.gd has it (the drawer)
var _from := 0.0  # leaving with the zoom the player chose in the house: eased back from there


func _init() -> void:
	add_child(camera)


## `zero`: the 2D pixel of the middle of cell (0, 0).
func follow(cam: Camera2D, zero := Vector2.ZERO) -> void:
	var view := cam.get_viewport()
	var half := view.get_visible_rect().size / 2.0
	var turn := view.get_canvas_transform()
	Iso3D.aim(camera, Iso3D.from_px(turn.affine_inverse() * half, zero), half.y * 2.0 / turn.get_scale().y)


## `at`: the hero's feet in 3D. `seen`: the size of the screen in its own pixels.
func frame(cam: Camera2D, at: Vector3, seen: Vector2, delta: float) -> void:
	if not cam.offset.is_equal_approx(_offset):  # (main.gd has set it)
		_down = cam.offset.y * cam.zoom.y
	var here := room.has_area()
	if not is_equal_approx(cam.zoom.x, _zoom):  # the player's fingers
		if here and _zoom > 0.0:
			_own = true
		else:
			_players = cam.zoom.x
			_in = 0.0
	if here:
		_last = room
		if not _own:
			_from = 0.0
	elif _own:
		_own = false
		if Settings.get_value("zoom_level") is float and is_equal_approx(float(Settings.get_value("zoom_level")), cam.zoom.x):
			Settings.set_value("zoom_level", _players)  # (chosen for that room only)
		_from = cam.zoom.x
	_in = move_toward(_in, 1.0 if here else 0.0, delta / EASE_S)
	var s := smoothstep(0.0, 1.0, _in)
	var zoom := cam.zoom.x
	var lean := Vector2.ZERO
	if _last.has_area() and _in > 0.0:
		var d := Vector2(_last.position - Iso3D.origin) + Vector2(_last.size) * 0.5 - Vector2(at.x, at.z)
		lean = Vector2((d.x - d.y) * 32.0, (d.x + d.y) * 16.0) * (LEAN * s)
	if not _own:
		zoom = _players * pow((_from if _from > 0.0 else _fit(seen)) / _players, s)
	cam.zoom = Vector2(zoom, zoom)
	cam.offset = Vector2(0.0, _down / zoom) + lean + aside
	_zoom = cam.zoom.x
	_offset = cam.offset



## The zoom that shows the whole room.
func _fit(size: Vector2) -> float:
	size.y -= 2.0 * _down  # (the drawer covers the lower part)
	var w := float(_last.size.x + _last.size.y)
	return clampf(minf(size.x / (w * 32.0 + RIM.x), size.y / (w * 16.0 + RIM.y)), ArtScale.zoom(FURTHEST), ArtScale.zoom(NEAREST))
