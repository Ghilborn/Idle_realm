class_name Speech
extends Node2D
## Words spoken aloud above a character's head (a spell's incantation), shown for as long as
## the speaking takes, then fading.
##   Speech.say(hero, "Vas Flam", Color(...), 1.6)

static func say(who: Node2D, words: String, col: Color, seconds: float, delay: float = 0.0, font_size: int = 18) -> void:
	if who == null or not who.is_inside_tree() or FloatingText.muted or not ItemPopup.enabled:
		return
	var s := Speech.new()
	s._size = font_size
	s._words = words
	s._col = col
	s._life = maxf(0.8, seconds + 0.5)
	s._t = -delay  # waits its turn in a conversation
	s.position = Vector2(0, -HeroSprites.ANCHOR.y - 6.0)
	s.z_index = 60
	who.add_child(s)


var _words := ""
var _col := Color.WHITE
var _life := 1.5
var _t := 0.0
var _size := 18


func _process(delta: float) -> void:
	_t += delta
	if _t >= _life:
		queue_free()
		return
	if get_parent() is Walker:  # (on a pier, upstairs: up with the head)
		position.y = -HeroSprites.ANCHOR.y - 6.0 - (get_parent() as Walker).head_lift()
	queue_redraw()


func _draw() -> void:
	if _t < 0.0:
		return
	var fade := clampf((_life - _t) / 0.4, 0.0, 1.0)
	var font := ThemeDB.fallback_font
	var size := _size
	var shown := mini(_words.length(), int(ceil(_words.length() * clampf(_t / maxf(0.2, _life - 0.5), 0.0, 1.0))))  # the words come out as they're spoken
	var text := _words.substr(0, shown)
	var w := font.get_string_size(_words, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var at := Vector2(-w / 2.0, 0)
	draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 5, Color(0, 0, 0, 0.85 * fade))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(_col.r, _col.g, _col.b, fade))
