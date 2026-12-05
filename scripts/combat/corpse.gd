class_name Corpse
extends Node2D
## The hero's body after death: holds everything they were carrying until it decays.
## Drawn as the last frame of the hero's death animation, dimmed, with a label.

var owner_name := ""
var cell: Vector2i
var items: Dictionary = {}  # id -> count
var gold := 0
var worn: Dictionary = {}  # equipment slot -> id: what the hero wore and held
var decay_at := 0.0
var retreats := 0  # times the hero ran from whatever guards it (Brain: patch up fully first; given up after GIVE_UP)

var _sprite: AnimatedSprite2D


func setup(world: WorldMap, at: Vector2i, hero_name: String, frames: SpriteFrames, facing: String,
		contents: Dictionary, gold_amount: int, decays: float) -> void:
	owner_name = hero_name
	cell = at
	items = contents.duplicate()
	gold = gold_amount
	decay_at = decays
	position = world.map_to_local(at)
	_sprite = AnimatedSprite2D.new()
	_sprite.sprite_frames = frames
	HeroSprites.fit(_sprite)
	var anim := "die_%s" % facing
	if frames.has_animation(anim):
		_sprite.animation = anim
		_sprite.frame = frames.get_frame_count(anim) - 1
	_sprite.modulate = Color(0.75, 0.7, 0.7)
	add_child(_sprite)
	name = "Corpse_%d_%d" % [at.x, at.y]
	queue_redraw()


func _draw() -> void:
	var font := ThemeDB.fallback_font
	var text := "Corpse of %s" % owner_name
	var size := 12
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	draw_string_outline(font, Vector2(-w / 2.0, -20), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.8))
	draw_string(font, Vector2(-w / 2.0, -20), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("d9d0c0"))
