class_name SwampCaveLayer
extends BogOasis3D
## The swamp cave in the game: the level the hero is in, whole, as the owner approved it (S5-13). Cave3D leaves these levels alone.

const SINK := 0.24  # its dry floor lies this high in its own measure; the game walks at 0

const NOWHERE := Vector3i(0, 0, -1)

var _shown := NOWHERE  # region and level that stand


static func is_here(lay: Dictionary) -> bool:
	return String(lay.get("style", "")) == "swamp_cave"


func step(delta: float) -> void:
	var here := NOWHERE
	if hero != null and Dungeons.is_dungeon(hero.cell):
		var at := Dungeons.locate(hero.cell)
		here = Vector3i(at["region"].x, at["region"].y, int(at["level"]))
	if here != _shown:
		_shown = here
		clear_rooms()
		if here != NOWHERE:
			var lay := world.generator.dungeons.level(Vector2i(here.x, here.y), here.z)
			if is_here(lay):
				_stand(lay)
	super.step(delta)


func _stand(lay: Dictionary) -> void:
	var low := Vector2i(1 << 30, 1 << 30)
	for c: Vector2i in lay.floor_cells:
		low = low.min(c)
	var room := build_swamp_cave_layout(view.grid, lay, posmod(world.generator.world_seed, 9973), Vector2(low - Vector2i(3, 3) - Iso3D.origin), false)
	(room.node as Node3D).position.y = -SINK


## The origin moved: the lamps move with the grid, the rooms here.
func shift(by: Vector3) -> void:
	for r: Dictionary in _rooms:
		(r.node as Node3D).position += by


func finish() -> void:
	clear_rooms()
