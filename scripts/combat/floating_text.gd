class_name FloatingText
extends Node2D
## A number or short word that floats up from a character and fades (damage, "miss", heals).

var text := ""
var color := Color.WHITE
static var muted := false  # catching up on time away: nobody is watching


static func spawn(parent: Node, at: Vector2, label: String, col: Color) -> void:
	if parent == null or not parent.is_inside_tree() or muted:
		return
	var f := FloatingText.new()
	f.text = label
	f.color = col
	f.position = at + Vector2(randf_range(-6, 6), -HeroSprites.ANCHOR.y + 30.0 - Walker.lift_at(parent, at))
	f.z_index = 50
	parent.add_child(f)
	var tw := f.create_tween()
	tw.set_parallel(true)
	tw.tween_property(f, "position:y", f.position.y - 28.0, 1.1)
	tw.tween_property(f, "modulate:a", 0.0, 1.1).set_delay(0.4)
	tw.chain().tween_callback(f.queue_free)


func _draw() -> void:
	var font := ThemeDB.fallback_font
	var size := 16
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	draw_string_outline(font, Vector2(-w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 4, Color(0, 0, 0, 0.85))
	draw_string(font, Vector2(-w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)
