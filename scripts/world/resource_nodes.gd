class_name ResourceNodes
extends RefCounted
## World-wide state of gatherable nodes (rocks and trees): how many units each has
## left, and when emptied ones regrow. Untouched nodes aren't stored at all; their
## starting amount comes from the world seed.

var generator: WorldGenerator
var regrow_seconds := 600.0

var _state: Dictionary = {}  # cell -> {left: int, regrow_at: float}


func _init(gen: WorldGenerator) -> void:
	generator = gen
	regrow_seconds = float(Gathering.data().get("regrow_seconds", 600))


## Units a fresh node at `cell` starts with (0 if it isn't a node).
func initial_units(cell: Vector2i) -> int:
	var kind := Gathering.kind_at(generator, cell)
	if kind == "":
		return 0
	var r := Gathering.units_range(kind)
	return r.x + int(generator.cell_random(cell, 9) * (r.y - r.x + 1))


func units_left(cell: Vector2i, now: float) -> int:
	if not _state.has(cell):
		return initial_units(cell)
	var s: Dictionary = _state[cell]
	if int(s["left"]) <= 0 and now >= float(s["regrow_at"]):
		_state.erase(cell)
		return initial_units(cell)
	return int(s["left"])


func available(cell: Vector2i, now: float) -> bool:
	return units_left(cell, now) > 0


## Takes one unit; returns false if the node was already empty.
func take(cell: Vector2i, now: float) -> bool:
	var left := units_left(cell, now)
	if left <= 0:
		return false
	left -= 1
	_state[cell] = {"left": left, "regrow_at": now + regrow_seconds}
	return true


## Seconds until an empty node regrows (0 if it has units).
func regrow_in(cell: Vector2i, now: float) -> float:
	if available(cell, now):
		return 0.0
	if not _state.has(cell):
		return 1.0e9  # not a rock or tree any more (cleared land): never comes back
	return maxf(0.0, float(_state[cell]["regrow_at"]) - now)
