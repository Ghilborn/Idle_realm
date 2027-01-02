class_name ResourceNodes
extends RefCounted
## World-wide state of gatherable nodes (rocks and trees): how many units each has
## left, and when emptied ones regrow. Untouched nodes aren't stored at all; their
## starting amount comes from the world seed.
##
## A rock mined out completely is removed from the map (WorldMap.remove_rock puts plain
## ground there) and comes back when it regrows; its state carries "removed".

var generator: WorldGenerator
var regrow_seconds := 600.0

## The latest game time any caller passed (the placeholder plant pictures use it to know what is picked).
var last_now := 0.0
var _state: Dictionary = {}  # cell -> {left: int, regrow_at: float, removed?: true}


func _init(gen: WorldGenerator) -> void:
	generator = gen
	regrow_seconds = float(Gathering.data().get("regrow_seconds", 600))


## Units a fresh node at `cell` starts with (0 if it isn't a node).
func initial_units(cell: Vector2i) -> int:
	var kind := Gathering.kind_at(generator, cell)
	if kind == "" and Sailing.is_open_sea(generator, cell):
		var s := Sailing.open_sea_units()  # (deep ocean: a shoal for the boat, not a node of the shore)
		return s.x + int(generator.cell_random(cell, 9) * (s.y - s.x + 1))
	if kind == "":
		return Foraging.units_at(generator, cell)  # (a berry bush, a mushroom patch, a herb clump)
	var r := Gathering.units_range(kind)
	return r.x + int(generator.cell_random(cell, 9) * (r.y - r.x + 1))


func units_left(cell: Vector2i, now: float) -> int:
	if not _state.has(cell):
		return initial_units(cell)
	var s: Dictionary = _state[cell]
	if s.has("removed"):
		return 0  # gone until WorldMap.restore_rocks puts it back
	if World3DView.wanted() and SwampLayer.is_mushroom(generator, cell):
		return 0  # (half chopped in an old save)
	if int(s["left"]) <= 0 and now >= float(s["regrow_at"]):
		_state.erase(cell)
		return initial_units(cell)
	return int(s["left"])


func available(cell: Vector2i, now: float) -> bool:
	return units_left(cell, now) > 0


## Takes up to `n` units; returns how many were taken (0 if the node was empty).
func take(cell: Vector2i, now: float, n: int = 1) -> int:
	last_now = maxf(last_now, now)
	var left := units_left(cell, now)
	var got := mini(n, left)
	if got <= 0:
		return 0
	_state[cell] = {"left": left - got, "regrow_at": now + _regrow_for(cell)}
	return got


## Seconds a node takes to regrow: a plant's own figure (data/foraging.json), else the general one.
func _regrow_for(cell: Vector2i) -> float:
	if Gathering.kind_at(generator, cell) != "":
		return regrow_seconds
	var rs: float = Foraging.regrow_seconds(Foraging.plant_at(generator, cell))
	return rs if rs > 0.0 else regrow_seconds


## Marks an emptied rock as removed from the map (until it regrows).
func mark_removed(cell: Vector2i, now: float) -> void:
	_state[cell] = {"left": 0, "regrow_at": now + regrow_seconds, "removed": true}


## Removed rocks whose regrow time has come: [cell, ...].
func due_to_return(now: float) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for cell: Vector2i in _state:
		var s: Dictionary = _state[cell]
		if s.has("removed") and now >= float(s["regrow_at"]):
			out.append(cell)
	return out


func forget(cell: Vector2i) -> void:
	_state.erase(cell)


## Seconds until an empty node regrows (0 if it has units).
func regrow_in(cell: Vector2i, now: float) -> float:
	if available(cell, now):
		return 0.0
	if not _state.has(cell):
		return 1.0e9  # not a rock or tree any more (cleared land): never comes back
	return maxf(0.0, float(_state[cell]["regrow_at"]) - now)
