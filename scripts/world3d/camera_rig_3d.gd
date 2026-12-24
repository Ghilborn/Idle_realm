class_name CameraRig3D
extends Node3D
## The 3D camera that sees exactly what a Camera2D sees (GUIDE.md 3.2). It has no will of its own: follow() every frame, after the
## hero and the 2D camera have moved.

var camera := Camera3D.new()


func _init() -> void:
	add_child(camera)


## `zero`: the 2D pixel of the middle of cell (0, 0).
func follow(cam: Camera2D, zero := Vector2.ZERO) -> void:
	var view := cam.get_viewport()
	var half := view.get_visible_rect().size / 2.0
	var turn := view.get_canvas_transform()
	Iso3D.aim(camera, Iso3D.from_px(turn.affine_inverse() * half, zero), half.y * 2.0 / turn.get_scale().y)
