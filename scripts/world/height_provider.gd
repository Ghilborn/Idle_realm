class_name HeightProvider
extends RefCounted
## Where height levels come from (WorldGenerator.set_height_provider). This base provider is
## flat: every cell is level 0 with no connector, and bounds() is empty, so nothing asks it.
## Subclasses: HeightPatch (stamped rectangles: the --demo=heights patch, tests); step 14.3
## adds one reading SettlementLayout.height / ramp.


## The relief byte of a cell (see Heights): level, connector kind and direction.
func relief_at(_cell: Vector2i) -> int:
	return 0


## Every cell with a non-zero relief byte lies inside this rectangle (empty: none do).
## The generator skips the provider entirely outside it, and the pathfinder keeps its fast
## grid search for regions that miss it.
func bounds() -> Rect2i:
	return Rect2i()
