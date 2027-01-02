class_name BarnWagon
extends RefCounted
## The wagon of the barns. It was baked with two of them, once at six tenths of its size and both times with its shafts to the barn's wall. The owner, 1 January
## 2027: "Is the wagon at the farm sized correctly?", "The wagon needs to face away from the house as well". So the baked one is not shown; one of the size he
## approved for the yards (S3-11) stands free beside the barn instead, its shafts to the open yard, ready for a horse. Without room for it a barn has none.

const SETS := ["barn_porch", "barn_corner"]
const SET := "barn_porch"
const PART := "front_wall_b"  # the baked wagon is all there is in this part of both
const WIDE := 2  # cells of ground
const LONG := 6


## The wagons of a town's barns that are not part of a farm.
static func lay(town: SettlementTown) -> void:
	for b: Dictionary in town.buildings:
		if String(b.get("set", "")) in SETS and not b.has("wagon"):
			stand(town, b, {})


## Puts the wagon beside this barn. free: cells that are kept for it and other things ({}: any open ground).
static func stand(town: SettlementTown, b: Dictionary, free: Dictionary) -> void:
	if not String(b.get("set", "")) in SETS:
		return
	b["wagon"] = false
	var side: String = SetCatalogue.DOOR_SIDES.find_key(String(b.door_side))
	# In cells of the set: a strip west of the barn, a cell or two off its wall. The set's south is what the camera sees: the street, or the open land when the
	# street is north, and there it stands further out, clear of the barn's corner.
	var back := SetCatalogue.plan_of(side) == "back"
	for off: Vector2i in [Vector2i(-4, 7 if back else 5), Vector2i(-3, 7 if back else 5), Vector2i(-4, 5), Vector2i(-3, 5), Vector2i(-3, 4)]:
		var cells: Array[Vector2i] = []
		for y in LONG:
			for x in WIDE:
				cells.append(SetCatalogue.to_world(b.set, side, b.rect, off + Vector2i(x, y)))
		var out := SetCatalogue.to_world(b.set, side, b.rect, off + Vector2i(0, LONG)) - SetCatalogue.to_world(b.set, side, b.rect, off + Vector2i(0, LONG - 1))
		if not cells.all(func(c: Vector2i) -> bool: return free.has(c) if not free.is_empty() else TownDressing._open(town, c, true)):
			continue
		var least := cells[0]
		var most := cells[0]
		for c in cells:
			town.block(c)
			free.erase(c)
			least = least.min(c)
			most = most.max(c)
		var r := Rect2i(least, most - least + Vector2i.ONE)
		var cell := r.position + r.size / 2
		var middle := Vector2(r.position) + Vector2(r.size) * 0.5 - Vector2(cell) - Vector2(0.5, 0.5)
		town.props.append({"cell": cell, "kind": "yard_thing", "x": middle.x, "z": middle.y, "pieces": [["st_wagon_full", 0.0, 0.0, 0.0, 1.45]], "turn": rad_to_deg(atan2(out.x, out.y)) + 3.0})
		town.layout.yards.append(Rect2i(r.position - town.origin, r.size))  # (no tree in it nor before it)
		b["wagon"] = true
		return


## The baked wagon is taken off the finished barn.
static func dress(part: MeshInstance3D) -> void:
	if part != null:
		part.mesh = null
