class_name HeightProvider
extends RefCounted
## Where height levels come from (WorldGenerator.set_height_provider). This base provider is
## flat: every cell is level 0 with no connector, and bounds() is empty, so nothing asks it.
## Subclasses: HeightPatch (stamped rectangles: the --demo=heights patch, tests) and
## SettlementRelief (the home city's and the villages' layouts, roadmap 14.3).


## The relief byte of a cell (see Heights): level, connector kind and direction.
func relief_at(_cell: Vector2i) -> int:
	return 0


## Every cell with a non-zero relief byte lies inside this rectangle (empty: none do).
func bounds() -> Rect2i:
	return Rect2i()


## True if some cell of `rect` may have a non-zero relief byte. The generator skips the
## provider for blocks where this is false, and the pathfinder keeps its fast grid search for
## regions where it is false. Providers made of several separate patches answer more tightly
## than one bounding rectangle.
func has_relief_in(rect: Rect2i) -> bool:
	var b := bounds()
	return b.size != Vector2i.ZERO and b.intersects(rect)


## True if this provider never raises anything (the generator then drops it).
func is_flat() -> bool:
	return bounds().size == Vector2i.ZERO
