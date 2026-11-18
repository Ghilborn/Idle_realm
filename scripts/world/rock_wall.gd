class_name RockWall
extends Node2D
## One block of voxel mine rock (tools/blender/render_kit.py, rock_0..3) standing in a cell
## round a mine or cave floor. It Y-sorts with the hero and fades near them like buildings do,
## so the chamber reads as walled in without hiding who is inside.

var piece := "rock_0"


func _ready() -> void:
	material = WorldMap.see_through
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _draw() -> void:
	var spr := PropArt.sprite_for(piece)
	if spr.is_empty():
		return
	var s := 1.0 / HeroSprites.TEX_SCALE
	var rect: Rect2 = spr[1]
	draw_texture_rect_region(spr[0], Rect2((spr[2] as Vector2) * s, rect.size * s), rect)
