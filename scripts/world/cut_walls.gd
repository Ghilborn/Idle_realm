class_name CutWalls
extends Node2D
## The walls of an upper floor of a baked design (BuildingDesigns), seen cut away: the far walls
## (drawn behind whoever is on the floor) or the near walls cut low (drawn in front). Each half
## is its own node so the Y-sort puts people between them.

var piece := ""


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## Both halves of floor `f`'s walls for building `b`, added to `parent`.
static func add_for(parent: Node2D, world: WorldMap, b: Dictionary, f: int) -> void:
	var rect: Rect2i = b["rect"]
	var base := "%s_%s" % [String(b["design"]), String(b.get("door_side", "+y"))]
	var anchor := world.map_to_local(Upstairs.on_floor(rect.end - Vector2i.ONE, f))
	for part: Array in [["_cutb", rect.position], ["_cutf", rect.end - Vector2i.ONE]]:
		if BuildingDesigns.sprite(base + String(part[0])).is_empty():
			continue
		var n := CutWalls.new()
		n.piece = base + String(part[0])
		n.position = world.map_to_local(Upstairs.on_floor(part[1], f))
		n.set_meta("anchor", anchor - n.position)
		parent.add_child(n)


func _draw() -> void:
	var spr := BuildingDesigns.sprite(piece)
	if spr.is_empty():
		return
	var s := 1.0 / HeroSprites.TEX_SCALE
	var rect: Rect2 = spr[1]
	var at: Vector2 = get_meta("anchor", Vector2.ZERO)
	draw_texture_rect_region(spr[0], Rect2(at + (spr[2] as Vector2) * s, rect.size * s), rect)
