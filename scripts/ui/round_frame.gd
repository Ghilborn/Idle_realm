class_name RoundFrame
extends Control
## A circular window: its children are clipped to a disc (used for the round minimap).
## `ring` is drawn on top as a border by a RoundRing sibling.

var fill := Color(0.055, 0.05, 0.045, 1.0)


func _ready() -> void:
	clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	resized.connect(queue_redraw)


func _draw() -> void:
	draw_circle(size / 2.0, minf(size.x, size.y) / 2.0, fill)
