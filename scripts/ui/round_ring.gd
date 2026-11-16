class_name RoundRing
extends Control
## A gold border ring over a round window; lets clicks through.

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _draw() -> void:
	var r := minf(size.x, size.y) / 2.0
	draw_arc(size / 2.0, r - 1.5, 0.0, TAU, 64, Color(0, 0, 0, 0.7), 5.0, true)
	draw_arc(size / 2.0, r - 2.0, 0.0, TAU, 64, Color("d9b44a"), 2.5, true)
