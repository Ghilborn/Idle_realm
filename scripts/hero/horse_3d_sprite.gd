class_name Horse3DSprite
extends Node2D
## A horse on its own (no rider), drawn live in 3D into the 2D world, as Hero3DSprite draws the hero: the hero's horse waiting at
## home or tied at a post. Horses of the scenery use the sheets made from the same model (Horses.sheet, tools/bake_horses.gd).

var horse_3d: Horse3D
var _viewport: SubViewport
var _camera: Camera3D
var _sprite: Sprite2D


func _init() -> void:
	name = "Horse3DSprite"
	_viewport = SubViewport.new()
	_viewport.transparent_bg = true
	_viewport.own_world_3d = true
	_viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_viewport)
	Hero3DSprite.light_stage(_viewport)
	_camera = Hero3DSprite.make_camera()
	_viewport.add_child(_camera)
	horse_3d = Horse3D.new()
	_viewport.add_child(horse_3d)
	_sprite = Sprite2D.new()
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_sprite)
	horse_3d.play("stand")


func _ready() -> void:
	add_to_group("quality_3d_actors")
	_sprite.texture = _viewport.get_texture()
	apply_quality_tier(Settings.quality_tier())


func apply_quality_tier(tier: int) -> void:
	var prof := Settings.quality_profile(tier)
	set_resolution(Hero3DSprite.frame_res(int(prof["res"]), Horses.FRAME))
	Hero3DSprite.set_quality(_viewport, prof)
	horse_3d.set_normal_maps(bool(prof["normal_maps"]))


func set_resolution(res_px: int) -> void:
	_viewport.size = Vector2i(res_px, res_px)
	Hero3DSprite.frame_camera(_camera, Horses.FRAME, Horses.FRAME_FEET)
	Hero3DSprite.frame_sprite(_sprite, res_px, Horses.FRAME, Horses.FRAME_FEET)


func show_horse(horse: Dictionary, facing: int, kind: String, saddled: bool = true) -> void:
	horse_3d.apply_look(horse, saddled)
	horse_3d.set_facing(facing)
	horse_3d.play(kind)


func _process(delta: float) -> void:
	if is_visible_in_tree():
		horse_3d.step(delta)
